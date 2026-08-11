"""Prompt builders for WeChat Moments / group chat marketing posters.

Platform specs (from research):
  - Vertical poster: 1080×1920px (9:16) for full-screen mobile
  - Square poster: 800×800px (1:1) for feed
  - Content: bold headline, selling point, call-to-action
  - Style: high-contrast, readable on small screens, mobile-first
"""

import json


POSTER_SYSTEM = (
    "You are an expert marketing poster designer for WeChat ecosystem. "
    "You create high-converting, visually striking posters for Moments and group chats. "
    "Always respond in Chinese for copy, English for image prompts."
)


def build_poster_script_prompt(analysis: dict, brief: dict) -> str:
    """Ask LLM to design the poster: headline, body, visual concept."""
    return f"""\
Design a WeChat Moments marketing poster for this product. Return strict JSON:

Product analysis:
{json.dumps(analysis, ensure_ascii=False, indent=2)}

Return JSON:
{{
  "headline": "主标题 (under 12 chars, bold, attention-grabbing)",
  "subheadline": "副标题 (under 20 chars, supporting the headline)",
  "selling_points": ["卖点1 (short bullet)", "卖点2", "卖点3"],
  "cta": "行动号召 (under 10 chars, e.g. '立即抢购', '扫码下单')",
  "image_prompt": "complete Seedream text-to-image prompt in English for generating this poster background and product arrangement"
}}

Design guidelines:
- The poster should feel premium and trustworthy
- Product should be the visual hero
- Leave space for text overlay (headline at top, CTA at bottom)
- Color palette should match the product's category mood
- The image_prompt must end with: "vertical poster composition, premium e-commerce marketing design, dramatic studio lighting, clean negative space for text overlay, product as hero"
"""


def build_poster_image_prompt(poster_spec: dict, analysis: dict) -> str:
    """Enrich the poster prompt with product details."""
    base = poster_spec.get("image_prompt", "")
    product_name = analysis.get("product_name", "this product")
    features = analysis.get("key_visual_features", [])
    return (
        f"{base}\n\n"
        f"Product: {product_name}. "
        f"Maintain product appearance identical to the reference image. "
        f"Key features to preserve: {', '.join(features[:5])}."
    )
