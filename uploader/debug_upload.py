"""Step-by-step debug upload: screenshot after EVERY action."""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

VIDEO = str(Path("backend/data/media/3e64bb155212/campaign/final-campaign-9x16.mp4").resolve())
TITLE = "远方的梦想 有机刺梨汁 验收测试B"
AUTH = "backend/data/taobao_auth.json"
SHOT_DIR = Path("/tmp/upload_debug")
SHOT_DIR.mkdir(exist_ok=True)

def shot(page, name):
    p = SHOT_DIR / f"{name}.png"
    page.screenshot(path=str(p))
    print(f"  [截图] {p}")

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    ctx = browser.new_context(storage_state=AUTH, locale="zh-CN", viewport={"width":1440,"height":900})
    page = ctx.new_page()

    # Step 1: Navigate
    print("Step 1: 打开内容中心")
    page.goto("https://myseller.taobao.com/home.htm/content-center", wait_until="domcontentloaded")
    page.wait_for_timeout(4000)
    print(f"  URL: {page.url}")
    print(f"  Title: {page.title()}")
    shot(page, "01_content_center")

    # Step 2: Click 发视频 icon
    print("\nStep 2: 点击发视频图标")
    try:
        page.locator(".pub-icon--CW3vVMNu").first.click(timeout=10000)
        page.wait_for_timeout(3000)
        print(f"  URL after click: {page.url}")
        shot(page, "02_after_pub_click")
    except Exception as e:
        print(f"  ❌ 失败: {e}")
        shot(page, "02_failed")

    # Step 3: 进入 iframe,点"上传视频"
    print("\nStep 3: iframe 内点上传视频")
    frame = page.frame_locator('iframe[title="发布器"]')
    try:
        # 先确认 iframe 是否存在
        frame_count = page.locator('iframe[title="发布器"]').count()
        print(f"  发布器 iframe 数量: {frame_count}")
        shot(page, "03_before_upload_click")
        if frame_count == 0:
            print("  ❌ 没有发布器 iframe!可能发视频点击没生效")
        else:
            frame.get_by_text("上传视频", exact=True).click(timeout=10000)
            page.wait_for_timeout(2000)
            shot(page, "03_after_upload_click")
    except Exception as e:
        print(f"  ❌ 失败: {e}")
        shot(page, "03_failed")

    # Step 4: set_input_files
    print("\nStep 4: 上传视频文件")
    try:
        frame.locator('input[type="file"]').set_input_files(VIDEO, timeout=10000)
        print(f"  文件已设置: {VIDEO}")
        page.wait_for_timeout(5000)
        shot(page, "04_after_set_file")
    except Exception as e:
        print(f"  ❌ 失败: {e}")
        shot(page, "04_failed")

    # Step 5: 等待上传完成,填标题
    print("\nStep 5: 等待上传完成并填写标题")
    try:
        title_box = frame.get_by_role("textbox", name="加个标题让内容更吸引人")
        title_box.click(timeout=120000)
        title_box.fill(TITLE)
        page.wait_for_timeout(1000)
        print(f"  标题已填: {TITLE}")
        shot(page, "05_title_filled")
    except Exception as e:
        print(f"  ❌ 失败: {e}")
        shot(page, "05_failed")

    # Step 6: 勾选AI内容
    print("\nStep 6: 勾选含AI生成内容")
    try:
        frame.get_by_role("radio", name="含AI生成内容").check(timeout=5000)
        page.wait_for_timeout(500)
        print("  已勾选")
        shot(page, "06_ai_checked")
    except Exception as e:
        print(f"  ⚠️ 跳过: {e}")
        shot(page, "06_ai_skip")

    # Step 7: 点发布
    print("\nStep 7: 点击发布内容")
    try:
        frame.get_by_role("button", name="发布内容").click(timeout=10000)
        page.wait_for_timeout(5000)
        print(f"  发布后 URL: {page.url}")
        shot(page, "07_after_publish")
    except Exception as e:
        print(f"  ❌ 失败: {e}")
        shot(page, "07_failed")

    # Step 8: 检查是否有错误提示
    print("\nStep 8: 检查发布结果")
    page.wait_for_timeout(2000)
    shot(page, "08_final")
    body_text = page.inner_text("body")
    for kw in ["成功", "失败", "错误", "发布", "审核", "提示", "请", "不能"]:
        if kw in body_text:
            # 找关键词周围的文字
            idx = body_text.find(kw)
            snippet = body_text[max(0,idx-20):idx+40].replace("\n"," ")
            print(f"  页面含'{kw}': ...{snippet}...")

    ctx.close()
    browser.close()
print("\n=== 调试完成,截图都在 /tmp/upload_debug/ ===")
