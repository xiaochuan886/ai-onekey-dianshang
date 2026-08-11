"""Unified publisher adapter: bridges our Task/Asset model to social-auto-upload.

Each platform (douyin/xiaohongshu/tencent/taobao) has its own async upload
method in social-auto-upload. This module provides a single synchronous
`publish()` entry point that:
  1. Resolves the task's assets (video file or image files)
  2. Resolves the platform copy (title, body, tags)
  3. Constructs the appropriate uploader class
  4. Runs the async upload via asyncio.run()
  5. Returns a structured result dict
"""

import asyncio
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional

# Add social-auto-upload to sys.path for imports
_SAU_ROOT = Path(__file__).resolve().parent.parent.parent.parent / "uploader" / "social-auto-upload"
if str(_SAU_ROOT) not in sys.path:
    sys.path.insert(0, str(_SAU_ROOT))

# Also add the uploader root for taobao.py
_UPLOADER_ROOT = Path(__file__).resolve().parent.parent.parent.parent / "uploader"
if str(_UPLOADER_ROOT) not in sys.path:
    sys.path.insert(0, str(_UPLOADER_ROOT))

from ..models import Task, TaskAsset


# ── Platform constants ──

SUPPORTED_PLATFORMS = ["douyin", "xiaohongshu", "tencent", "taobao"]

# task_type → suitable publish platforms mapping
TASK_PLATFORM_MAP = {
    "video":     ["douyin", "tencent", "taobao"],      # video → video platforms
    "xhs_image": ["xiaohongshu", "douyin"],              # images → note platforms
    "poster":    [],                                      # poster is for WeChat Moments, not auto-published yet
    "whitebg":   [],                                      # whitebg is for e-commerce listing, not social
    "detail_page": [],                                    # detail page is for e-commerce listing
}


def get_platforms_for_task(task_type: str) -> list[str]:
    """Return list of platforms this task type can be published to."""
    return TASK_PLATFORM_MAP.get(task_type, [])


# ── Asset resolution ──

def _get_video_path(assets: list[TaskAsset]) -> Optional[str]:
    """Find the final video file path from task assets."""
    for a in assets:
        if a.asset_type == "final_video" and a.file_path:
            return a.file_path
    return None


def _get_image_paths(assets: list[TaskAsset]) -> list[str]:
    """Find all publishable image paths from task assets (xhs_image, poster, etc.)."""
    image_types = ["xhs_image", "poster", "whitebg_image", "optimized_image"]
    paths = []
    for a in assets:
        if a.asset_type in image_types and a.file_path and Path(a.file_path).exists():
            paths.append(a.file_path)
    return paths


def _get_copy(task: Task, platform: str) -> dict:
    """Extract title/body/tags from task's platform_copy for the given platform."""
    pc = task.get_json("platform_copy")

    # For xhs_image tasks, copy is under "xiaohongshu"
    # For video tasks, copy has per-platform keys
    platform_key = platform if platform in pc else "xiaohongshu"
    copy = pc.get(platform_key, pc.get(platform, {}))

    # Fallback: use any available copy
    if not copy and pc:
        copy = next(iter(pc.values()), {})

    return {
        "title": copy.get("title", ""),
        "body": copy.get("body", ""),
        "tags": copy.get("tags", []),
    }


# ── Publish result ──

def _result(status: str, platform: str, message: str = "", url: str = "") -> dict:
    return {"status": status, "platform": platform, "message": message, "url": url}


# ── Platform publishers ──

async def _publish_douyin(task: Task, assets: list[TaskAsset], account_file: str, copy: dict) -> dict:
    """Publish to Douyin (video or image note)."""
    from uploader.douyin_uploader.main import (
        DouYinVideo, DouYinNote, DOUYIN_PUBLISH_STRATEGY_IMMEDIATE,
    )

    video_path = _get_video_path(assets)
    image_paths = _get_image_paths(assets)
    title = copy["title"] or "好物推荐"
    tags = copy["tags"][:5] if copy["tags"] else []
    desc = copy["body"]

    if video_path:
        app = DouYinVideo(
            title=title,
            file_path=Path(video_path),
            tags=tags,
            publish_date=0,  # 0 = immediate
            account_file=account_file,
            desc=desc,
            publish_strategy=DOUYIN_PUBLISH_STRATEGY_IMMEDIATE,
        )
        await app.douyin_upload_video()
        return _result("published", "douyin", "视频发布成功")
    elif image_paths:
        app = DouYinNote(
            image_paths=[Path(p) for p in image_paths[:9]],
            note=desc or title,
            tags=tags,
            publish_date=0,
            account_file=account_file,
            title=title,
            publish_strategy=DOUYIN_PUBLISH_STRATEGY_IMMEDIATE,
        )
        await app.douyin_upload_note()
        return _result("published", "douyin", "图文发布成功")
    else:
        return _result("failed", "douyin", "No video or image assets found")


async def _publish_xiaohongshu(task: Task, assets: list[TaskAsset], account_file: str, copy: dict) -> dict:
    """Publish to Xiaohongshu (image note or video)."""
    from uploader.xiaohongshu_uploader.main import (
        XiaoHongShuNote, XiaoHongShuVideo, XIAOHONGSHU_PUBLISH_STRATEGY_IMMEDIATE,
    )

    image_paths = _get_image_paths(assets)
    video_path = _get_video_path(assets)
    title = copy["title"] or "好物分享"
    tags = copy["tags"][:5] if copy["tags"] else []
    desc = copy["body"]

    if image_paths:
        app = XiaoHongShuNote(
            image_paths=[Path(p) for p in image_paths[:9]],
            note=desc or title,
            tags=tags,
            publish_date=0,
            account_file=account_file,
            title=title,
            publish_strategy=XIAOHONGSHU_PUBLISH_STRATEGY_IMMEDIATE,
        )
        await app.xhs_upload_note()
        return _result("published", "xiaohongshu", "小红书图文发布成功")
    elif video_path:
        app = XiaoHongShuVideo(
            title=title,
            file_path=Path(video_path),
            tags=tags,
            publish_date=0,
            account_file=account_file,
            desc=desc,
            publish_strategy=XIAOHONGSHU_PUBLISH_STRATEGY_IMMEDIATE,
        )
        await app.xhs_upload_video()
        return _result("published", "xiaohongshu", "小红书视频发布成功")
    else:
        return _result("failed", "xiaohongshu", "No image or video assets found")


async def _publish_tencent(task: Task, assets: list[TaskAsset], account_file: str, copy: dict) -> dict:
    """Publish to WeChat Channels (视频号, video only)."""
    from uploader.tencent_uploader.main import (
        TencentVideo, TENCENT_PUBLISH_STRATEGY_IMMEDIATE,
    )

    video_path = _get_video_path(assets)
    if not video_path:
        return _result("failed", "tencent", "视频号仅支持视频发布，未找到视频素材")

    title = copy["title"] or "好物推荐"
    tags = copy["tags"][:5] if copy["tags"] else []
    desc = copy["body"]

    app = TencentVideo(
        title=title,
        file_path=Path(video_path),
        tags=tags,
        publish_date=0,
        account_file=account_file,
        desc=desc,
        publish_strategy=TENCENT_PUBLISH_STRATEGY_IMMEDIATE,
    )
    await app.tencent_upload_video()
    return _result("published", "tencent", "视频号发布成功")


def _publish_taobao(task: Task, assets: list[TaskAsset], account_file: str, copy: dict) -> dict:
    """Publish to Taobao content center (video only, synchronous)."""
    from taobao import upload_video

    video_path = _get_video_path(assets)
    if not video_path:
        return _result("failed", "taobao", "淘宝仅支持视频发布，未找到视频素材")

    title = copy["title"] or "好物推荐"
    result = upload_video(
        video_path=video_path,
        title=title,
        auth_state=account_file,
        mark_ai_generated=True,
        headless=False,  # Taobao needs headed for iframe interaction
    )
    status = "published" if result.get("status") == "published" else "failed"
    return _result(status, "taobao", result.get("message", ""), result.get("published_url", ""))


# ── Main entry point ──

# Platform → async publisher mapping
_ASYNC_PUBLISHERS = {
    "douyin": _publish_douyin,
    "xiaohongshu": _publish_xiaohongshu,
    "tencent": _publish_tencent,
}

# Platform → sync publisher mapping
_SYNC_PUBLISHERS = {
    "taobao": _publish_taobao,
}


def publish(task: Task, platform: str, account_file: str, assets: list[TaskAsset]) -> dict:
    """Publish a task's content to the specified platform.

    Args:
        task: The Task ORM object (needs platform_copy JSON)
        platform: One of SUPPORTED_PLATFORMS
        account_file: Path to the Playwright storage_state JSON
        assets: List of TaskAsset objects

    Returns:
        dict with keys: status, platform, message, url
    """
    if platform not in SUPPORTED_PLATFORMS:
        return _result("failed", platform, f"Unsupported platform: {platform}")

    if not Path(account_file).exists():
        return _result("failed", platform, f"Account file not found: {account_file}. Please login first.")

    copy = _get_copy(task, platform)

    try:
        if platform in _ASYNC_PUBLISHERS:
            # Run async publisher in event loop
            publisher = _ASYNC_PUBLISHERS[platform]
            return asyncio.run(publisher(task, assets, account_file, copy))
        elif platform in _SYNC_PUBLISHERS:
            publisher = _SYNC_PUBLISHERS[platform]
            return publisher(task, assets, account_file, copy)
        else:
            return _result("failed", platform, f"No publisher implemented for {platform}")
    except Exception as e:
        return _result("failed", platform, f"{type(e).__name__}: {e}")


# ── Account login (cookie generation) ──

def setup_login(platform: str, account_file: str, qrcode_callback=None) -> dict:
    """Trigger QR-code login for a platform, saving credentials to account_file.

    Returns dict with status and optional qrcode data.
    """
    account_path = Path(account_file)
    account_path.parent.mkdir(parents=True, exist_ok=True)

    try:
        if platform == "douyin":
            from uploader.douyin_uploader.main import douyin_setup
            result = asyncio.run(douyin_setup(
                account_path, handle=True, return_detail=True,
                qrcode_callback=qrcode_callback, headless=False,
            ))
            return {"status": "success", "account_file": str(account_path), "detail": result}
        elif platform == "xiaohongshu":
            from uploader.xiaohongshu_uploader.main import xiaohongshu_setup
            result = asyncio.run(xiaohongshu_setup(
                account_path, handle=True, return_detail=True,
                qrcode_callback=qrcode_callback, headless=False,
            ))
            return {"status": "success", "account_file": str(account_path), "detail": result}
        elif platform == "tencent":
            from uploader.tencent_uploader.main import tencent_setup
            result = asyncio.run(tencent_setup(
                account_path, handle=True, return_detail=True,
                qrcode_callback=qrcode_callback, headless=False,
            ))
            return {"status": "success", "account_file": str(account_path), "detail": result}
        elif platform == "taobao":
            from taobao import setup_login as taobao_login
            taobao_login(str(account_path))
            return {"status": "success", "account_file": str(account_path)}
        else:
            return {"status": "failed", "message": f"Unsupported platform: {platform}"}
    except Exception as e:
        return {"status": "failed", "message": f"{type(e).__name__}: {e}"}
