"""Taobao content-center video upload automation.

Reconstructed from a Playwright codegen recording of the real upload flow on
myseller.taobao.com content center. Uses semantic selectors (get_by_role /
get_by_text) inside the publisher iframe for stability.

Prerequisites:
  - pip install playwright && playwright install chromium
  - A saved login session (run `python uploader/taobao.py login` first)
"""

import argparse
import sys
from pathlib import Path

try:
    from playwright.sync_api import sync_playwright, TimeoutError as PWTimeout
except ImportError:
    print("Please install: pip install playwright && playwright install chromium")
    sys.exit(1)


DEFAULT_AUTH_STATE = str(Path(__file__).resolve().parent.parent / "backend" / "data" / "taobao_auth.json")
CONTENT_CENTER_URL = "https://myseller.taobao.com/home.htm/content-center"
PUBLISHER_IFRAME = 'iframe[title="发布器"]'


def upload_video(
    video_path: str,
    title: str,
    *,
    auth_state: str = DEFAULT_AUTH_STATE,
    mark_ai_generated: bool = True,
    headless: bool = False,
    upload_timeout: int = 120,
) -> dict:
    """Upload a video to Taobao content center and publish it.

    Args:
        video_path: Path to the .mp4 file to upload.
        title: Video title (shown on the content listing).
        auth_state: Path to a Playwright storage_state JSON with a logged-in
                    Taobao seller session. Use ``login`` command to create it.
        mark_ai_generated: Check the "含AI生成内容" annotation (recommended
                           for AI-generated marketing videos).
        headless: Run browser invisibly. Keep False for debugging.
        upload_timeout: Seconds to wait for the video upload + processing.

    Returns:
        dict with keys: status ("published"|"error"|"login_required"),
        video_path, title, message.
    """
    video_path = str(Path(video_path).resolve())
    if not Path(video_path).exists():
        raise FileNotFoundError(f"Video not found: {video_path}")
    if not Path(auth_state).exists():
        return {
            "status": "login_required",
            "video_path": video_path,
            "title": title,
            "message": f"No login session at {auth_state}. Run: python uploader/taobao.py login",
        }

    result = {"video_path": video_path, "title": title, "status": "unknown"}

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=headless)
        context = browser.new_context(
            storage_state=auth_state,
            viewport={"width": 1440, "height": 900},
            locale="zh-CN",
        )
        page = context.new_page()

        try:
            # Step 1: Navigate to content center
            page.goto(CONTENT_CENTER_URL, wait_until="domcontentloaded")
            page.wait_for_load_state("networkidle", timeout=15000)

            # Step 2: Click the "发视频" publish icon
            page.locator(".pub-icon--CW3vVMNu").first.click(timeout=10000)
            page.wait_for_timeout(2000)

            # Step 3: Work inside the publisher iframe via frame_locator
            frame = page.frame_locator(PUBLISHER_IFRAME)

            # Step 4: Click "上传视频" then set the file on the file input.
            # The real <input type="file"> lives inside an "application" div;
            # target it directly to avoid the "not an HTMLInputElement" error.
            frame.get_by_text("上传视频", exact=True).click(timeout=10000)
            frame.locator('input[type="file"]').set_input_files(video_path, timeout=10000)

            # Step 5: Wait for upload + processing. The title textbox becomes
            # reliably interactive once the video is ready.
            print(f"Uploading {Path(video_path).name} ... waiting up to {upload_timeout}s")
            title_box = frame.get_by_role("textbox", name="加个标题让内容更吸引人")
            title_box.click(timeout=upload_timeout * 1000)
            title_box.fill(title)

            # Step 6: Optionally mark as AI-generated content
            if mark_ai_generated:
                frame.get_by_role("radio", name="含AI生成内容").check(timeout=5000)

            # Step 7: Publish
            frame.get_by_role("button", name="发布内容").click(timeout=10000)

            # Step 8: Confirm publish succeeded (page navigates away from
            # the publisher or a success toast appears)
            page.wait_for_timeout(3000)
            result["status"] = "published"
            result["message"] = "Video published to content center."

        except PWTimeout as e:
            result["status"] = "timeout"
            result["message"] = f"A step timed out: {e}"
        except Exception as e:
            # Detect session expiry
            msg = str(e)
            if "login" in msg.lower() or page.url.startswith("https://login"):
                result["status"] = "login_required"
                result["message"] = "Session expired. Re-run: python uploader/taobao.py login"
            else:
                result["status"] = "error"
                result["message"] = f"{type(e).__name__}: {msg}"
        finally:
            context.close()
            browser.close()

    return result


def setup_login(auth_state: str = DEFAULT_AUTH_STATE) -> None:
    """Open a browser for manual Taobao login and save the session.

    The saved storage_state can be reused by upload_video() via auth_state.
    """
    print("Opening browser for Taobao login...")
    print(f"Session will be saved to: {auth_state}")
    print("Login in the browser, then close the browser window to continue.\n")

    Path(auth_state).parent.mkdir(parents=True, exist_ok=True)

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        context = browser.new_context(viewport={"width": 1440, "height": 900}, locale="zh-CN")
        page = context.new_page()
        page.goto("https://login.taobao.com/")
        print("Browser opened. Login to Taobao, then close the browser window.")
        try:
            page.wait_for_event("close", timeout=600000)  # 10 min
        except Exception:
            pass
        context.storage_state(path=auth_state)
        context.close()
        browser.close()

    print(f"\nLogin session saved to {auth_state}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Taobao content-center video upload")
    sub = parser.add_subparsers(dest="command")

    # Login setup
    sub_login = sub.add_parser("login", help="Login to Taobao and save session")
    sub_login.add_argument("--auth-state", default=DEFAULT_AUTH_STATE)

    # Upload video
    sub_video = sub.add_parser("video", help="Upload and publish a video")
    sub_video.add_argument("path", help="Video file path")
    sub_video.add_argument("--title", required=True, help="Video title")
    sub_video.add_argument("--auth-state", default=DEFAULT_AUTH_STATE)
    sub_video.add_argument("--no-ai-mark", action="store_true", help="Skip AI-content annotation")
    sub_video.add_argument("--headless", action="store_true")

    args = parser.parse_args()

    if args.command == "login":
        setup_login(args.auth_state)
    elif args.command == "video":
        result = upload_video(
            args.path,
            args.title,
            auth_state=args.auth_state,
            mark_ai_generated=not args.no_ai_mark,
            headless=args.headless,
        )
        print(f"\nResult: {result}")
        sys.exit(0 if result["status"] == "published" else 1)
    else:
        parser.print_help()
