"""Prompt builders for Xiaohongshu (小红书) image-text notes.

Platform specs (from research):
  - Aspect ratio: 3:4 (portrait), recommended 1080×1440px
  - Max 18 images per note (we generate 3-6 for MVP)
  - Style: authentic, lifestyle, "种草" (seeding/recommendation) tone
  - Cover image is critical for CTR
"""

import json


XHS_SCRIPT_SYSTEM = (
    "You are a Xiaohongshu (小红书) content strategist and visual designer. "
    "You create authentic, high-engagement 种草 image notes. "
    "Always respond in Chinese for copy, English for image prompts."
)


def build_xhs_script_prompt(analysis: dict, brief: dict, image_count: int = 4) -> str:
    """Ask LLM to plan the Xiaohongshu note: image sequence + captions."""
    return f"""\
Design a {image_count}-image Xiaohongshu note for this product. Return strict JSON:

Product analysis:
{json.dumps(analysis, ensure_ascii=False, indent=2)}

Return JSON:
{{
  "title": "小红书笔记标题 (under 20 chars, catchy, with emoji, no hashtags)",
  "images": [
    {{
      "image_id": 1,
      "role": "cover|detail|scenario|comparison|summary",
      "caption": "这张图的配文 (Chinese, authentic personal tone)",
      "image_prompt": "complete Seedream text-to-image prompt in English for this image"
    }}
  ],
  "body": "完整笔记正文 (Chinese, 3-5 sentences, personal recommendation tone, with emoji, natural)",
  "tags": ["标签1", "标签2", "标签3", "标签4", "标签5"]
}}

Design guidelines:
- Image 1 must be a scroll-stopping cover: product in a beautiful lifestyle setting, warm and inviting
- Mix close-up product details with real-life usage scenarios
- Style should feel authentic and user-generated, NOT like an ad
- Soft warm lighting, cozy aesthetic, "小红书风" (clean, bright, lifestyle)
- Each image_prompt must end with: "3:4 portrait composition, xiaohongshu aesthetic, authentic lifestyle photography, soft warm lighting"
"""


def build_xhs_image_prompt(image_spec: dict, analysis: dict) -> str:
    """Enrich the LLM-generated prompt with product consistency anchors."""
    base = image_spec.get("image_prompt", "")
    features = analysis.get("key_visual_features", [])
    return (
        f"{base}\n\n"
        f"Maintain product appearance identical to the reference image. "
        f"Key features to preserve: {', '.join(features[:5])}."
    )
