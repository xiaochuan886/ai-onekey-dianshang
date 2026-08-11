"""LLM service wrapping Volcano Ark chat completions (OpenAI-compatible)."""

import io
import json
import base64
from pathlib import Path
import httpx
from openai import OpenAI
from PIL import Image
from ..config import settings

# Volcano Ark vision models reject images larger than 10 MiB.
_VISION_MAX_BYTES = 10 * 1024 * 1024
# Downscale very large images before encoding; 2048px is plenty for analysis.
_VISION_MAX_DIM = 2048


def _encode_image_for_vision(image_path: str) -> tuple[str, str]:
    """Read an image and return (mime, base64) sized within Ark's 10 MiB limit.

    PNGs are re-encoded as JPEG and/or downscaled when they exceed the limit;
    images already under the limit pass through unchanged.
    """
    p = Path(image_path).resolve()
    raw = p.read_bytes()

    mime = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".webp": "image/webp"}.get(
        p.suffix.lower(), "image/jpeg"
    )

    if len(raw) <= _VISION_MAX_BYTES:
        return mime, base64.b64encode(raw).decode()

    # Oversize: open, downscale, re-encode as JPEG until it fits.
    img = Image.open(io.BytesIO(raw))
    if img.mode in ("RGBA", "P"):
        img = img.convert("RGB")
    img.thumbnail((_VISION_MAX_DIM, _VISION_MAX_DIM))

    for quality in (90, 80, 70, 60, 50):
        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=quality)
        data = buf.getvalue()
        if len(data) <= _VISION_MAX_BYTES:
            return "image/jpeg", base64.b64encode(data).decode()

    # Last resort: smallest attempt already produced.
    return "image/jpeg", base64.b64encode(data).decode()


def _client() -> OpenAI:
    # Force HTTP/1.1: the OpenAI SDK defaults to HTTP/2 negotiation, which
    # causes multi-minute hangs against Volcano Ark before degrading to
    # HTTP/1.1. A plain HTTP/1.1 client brings latency from ~187s down to ~3s.
    http_client = httpx.Client(
        timeout=httpx.Timeout(120.0, connect=15.0),
        http2=False,
    )
    return OpenAI(
        api_key=settings.ark_api_key,
        base_url=settings.ark_base_url,
        http_client=http_client,
    )


def chat(
    system: str,
    user: str,
    *,
    json_mode: bool = False,
    temperature: float = 0.8,
    max_tokens: int = 4096,
) -> str:
    """Single-turn chat completion. Returns the assistant message text."""
    client = _client()
    kwargs = {
        "model": settings.llm_model,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        "temperature": temperature,
        "max_tokens": max_tokens,
    }
    if json_mode:
        kwargs["response_format"] = {"type": "json_object"}
    resp = client.chat.completions.create(**kwargs)
    return resp.choices[0].message.content or ""


def chat_json(
    system: str,
    user: str,
    *,
    temperature: float = 0.8,
    max_tokens: int = 4096,
) -> dict:
    """Chat completion that returns parsed JSON."""
    raw = chat(system, user, json_mode=True, temperature=temperature, max_tokens=max_tokens)
    return _extract_json(raw)


def vision_chat(
    system: str,
    user: str,
    image_path: str,
    *,
    json_mode: bool = False,
    temperature: float = 0.5,
) -> str:
    """Chat with a vision-capable model, sending one local image."""
    client = _client()
    mime, b64 = _encode_image_for_vision(image_path)
    content = [
        {"type": "text", "text": user},
        {"type": "image_url", "image_url": {"url": f"data:{mime};base64,{b64}"}},
    ]
    kwargs = {
        "model": settings.llm_model,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": content},
        ],
        "temperature": temperature,
    }
    if json_mode:
        kwargs["response_format"] = {"type": "json_object"}
    resp = client.chat.completions.create(**kwargs)
    return resp.choices[0].message.content or ""


def vision_chat_json(system: str, user: str, image_path: str, *, temperature: float = 0.5) -> dict:
    raw = vision_chat(system, user, image_path, json_mode=True, temperature=temperature)
    return _extract_json(raw)


def _extract_json(text: str) -> dict:
    text = text.strip()
    if text.startswith("```"):
        lines = text.splitlines()
        if len(lines) >= 3:
            text = "\n".join(lines[1:-1]).strip()
    return json.loads(text)
