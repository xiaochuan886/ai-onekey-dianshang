"""Seedance video generation service via Volcano Ark SDK."""

import time
import base64
from pathlib import Path
from typing import Optional, Literal

import httpx

try:
    from volcenginesdkarkruntime import Ark
except ImportError:
    Ark = None  # type: ignore

from ..config import settings

Role = Literal["first_frame", "last_frame", "reference_image"]


def _client():
    if Ark is None:
        raise RuntimeError("volcengine-python-sdk[ark] is not installed")
    # Force HTTP/1.1: same HTTP/2 hang issue as the OpenAI SDK (see llm.py).
    http_client = httpx.Client(
        timeout=httpx.Timeout(connect=15.0, read=600.0, write=600.0, pool=600.0),
        http2=False,
    )
    return Ark(
        base_url=settings.ark_base_url,
        api_key=settings.ark_api_key,
        http_client=http_client,
    )


def _data_url(path: str) -> str:
    p = Path(path).resolve()
    mime = {".jpg": "image/jpeg", ".jpeg": "image/jpeg",
            ".png": "image/png", ".webp": "image/webp"}.get(p.suffix.lower(), "image/jpeg")
    b64 = base64.b64encode(p.read_bytes()).decode()
    return f"data:{mime};base64,{b64}"


def generate_video(
    prompt: str,
    references: list[tuple[str, Role]],
    *,
    ratio: str = "9:16",
    duration: int = 15,
    resolution: str = "720p",
    model: Optional[str] = None,
) -> str:
    """Generate a video with multi-image references.

    *references* is a list of (image_path_or_url, role) tuples.
    Seedance 2.0 accepts up to 9 images, but first/last_frame roles CANNOT be
    mixed with reference_image roles — so callers should pick ONE mode:

      - Storyboard mode (recommended): all references use "reference_image",
        and the prompt references them via @图片1, @图片2, ...
      - First/last frame mode: use "first_frame" and/or "last_frame" only.

    Returns the remote video URL on success.
    """
    if len(references) > 9:
        raise ValueError("Seedance 2.0 supports at most 9 images per request")

    client = _client()
    model = model or settings.video_model

    content = []
    for src, role in references:
        url = src if src.startswith(("http://", "https://")) else _data_url(src)
        content.append({
            "type": "image_url",
            "role": role,
            "image_url": {"url": url},
        })
    content.append({"type": "text", "text": prompt})

    task = client.content_generation.tasks.create(
        model=model,
        content=content,
        duration=duration,
        watermark=False,
        ratio=ratio,
        resolution=resolution,
    )

    return _wait(client, task.id)


def generate_segment(
    image_path: str,
    prompt: str,
    *,
    ratio: str = "9:16",
    duration: int = 7,
    resolution: str = "720p",
    model: Optional[str] = None,
) -> str:
    """Legacy single-image video generation (treats image as first frame).

    Kept for backward compatibility. New code should use generate_video().
    """
    return generate_video(
        prompt=prompt,
        references=[(image_path, "first_frame")],
        ratio=ratio,
        duration=duration,
        resolution=resolution,
        model=model,
    )


def _wait(client, task_id: str, max_attempts: int = 90, interval: int = 8) -> str:
    for _ in range(max_attempts):
        result = client.content_generation.tasks.get(task_id=task_id)
        if result.status == "succeeded":
            return result.content.video_url
        if result.status == "failed":
            raise RuntimeError(f"Video generation failed: {result.error}")
        time.sleep(interval)
    raise TimeoutError(f"Video generation timed out after {max_attempts * interval}s: {task_id}")
