"""Image generation service via Volcano Ark images API (Seedream)."""

import base64
from pathlib import Path
from typing import Optional
import httpx

from ..config import settings

# Seedream 5.0 requires at least 3,686,400 pixels (≈1920×1920),
# and allows at most 4,624,220 pixels (≈2150×2150).
_RATIO_MAP = {
    "9:16": "1440x2560",
    "16:9": "2560x1440",
    "1:1": "1920x1920",
    "3:4": "1536x2048",   # Xiaohongshu portrait
}
# Storyboard sheets: 2×3 grid, square canvas within pixel limit.
# 2048×2048 = 4,194,304 px (under 4,624,220 max).
_STORYBOARD_SIZE = "2048x2048"
# Detail page sections: 750px wide standard, tall vertical
_DETAIL_PAGE_SIZE = "1440x2160"


def _resolve_size(size: str) -> str:
    if size == "storyboard":
        return _STORYBOARD_SIZE
    if size == "detail_page":
        return _DETAIL_PAGE_SIZE
    for keyword, pixels in _RATIO_MAP.items():
        if keyword in size:
            return pixels
    return size


def _encode_reference(path: str) -> str:
    """Read an image file and return a base64 data URL."""
    p = Path(path).resolve()
    mime = {".jpg": "image/jpeg", ".jpeg": "image/jpeg",
            ".png": "image/png", ".webp": "image/webp"}.get(p.suffix.lower(), "image/jpeg")
    b64 = base64.b64encode(p.read_bytes()).decode()
    return f"data:{mime};base64,{b64}"


def generate_image(
    prompt: str,
    out_path: str,
    *,
    size: str = "9:16",
    model: Optional[str] = None,
    reference_image: Optional[str] = None,
) -> str:
    """Generate an image and save it to out_path.

    When *reference_image* is given, Seedream uses it as a subject-consistency
    reference (image-to-image fusion) so the generated image preserves the
    product's appearance from the reference.
    """
    model = model or settings.image_model
    out_p = Path(out_path).resolve()
    out_p.parent.mkdir(parents=True, exist_ok=True)

    url = f"{settings.ark_base_url}/images/generations"
    headers = {
        "Authorization": f"Bearer {settings.ark_api_key}",
        "Content-Type": "application/json",
    }
    body: dict = {
        "model": model,
        "prompt": prompt,
        "size": _resolve_size(size),
        "response_format": "b64_json",
    }
    if reference_image:
        body["image"] = _encode_reference(reference_image)

    resp = httpx.post(url, json=body, headers=headers, timeout=180)
    resp.raise_for_status()
    image_b64 = resp.json()["data"][0]["b64_json"]
    out_p.write_bytes(base64.b64decode(image_b64))
    return str(out_p)
