"""Prompt builders for product detail page images.

Platform specs (from research):
  - Width: 750px (Taobao/JD/Douyin standard)
  - Total height: ≤15000px
  - Content: selling points, ingredients/specs, usage scenarios, brand story
  - Each section is a separate image, stacked vertically

Strategy: generate individual section images (750px wide), the frontend
or downstream tool can stack them. Each section image is a standalone
graphic combining text + product shot + visual design.
"""

import json


DETAIL_PAGE_SYSTEM = (
    "You are an expert e-commerce detail page designer. "
    "You create high-converting product detail page sections. "
    "Always respond in Chinese."
)


def build_detailpage_script_prompt(analysis: dict, brief: dict, section_count: int = 5) -> str:
    """Ask the LLM to design the detail page structure (sections + copy + visual descriptions)."""
    return f"""\
Based on this product analysis, design a {section_count}-section product detail page (详情页).

Product analysis:
{json.dumps(analysis, ensure_ascii=False, indent=2)}

Each section should be a standalone image module (750px wide). Return strict JSON:
{{
  "sections": [
    {{
      "section_id": 1,
      "title": "section title in Chinese",
      "copy": "main text content for this section (Chinese, concise marketing copy)",
      "visual_description": "detailed description of what this image should look like for AI generation (background, product placement, mood, text layout hint)",
      "image_prompt": "a complete Seedream text-to-image prompt in English for generating this section image, including product placement, background, lighting, and design aesthetic"
    }}
  ]
}}

Design guidelines:
- Section 1: Hero/brand intro — product hero shot with brand atmosphere
- Section 2: Core selling point — highlight the #1 differentiator
- Section 3: Material/ingredient close-up — texture and quality proof
- Section 4: Usage scenario — product in real-life context
- Section 5: Trust/authority — certifications, reviews, or brand promise

Each image_prompt must mention: "maintain product appearance identical to reference image" and "e-commerce detail page section design, 750px wide, professional layout".
"""


def build_detailpage_section_prompt(section: dict, analysis: dict) -> str:
    """Use the LLM-generated image_prompt for each section, enriched with product context."""
    base_prompt = section.get("image_prompt", section.get("visual_description", ""))
    product_name = analysis.get("product_name", "this product")
    features = analysis.get("key_visual_features", [])

    return (
        f"{base_prompt}\n\n"
        f"Product: {product_name}.\n"
        f"Must preserve these features from the reference image: {', '.join(features[:5])}.\n"
        f"E-commerce detail page section, vertical format, professional graphic design quality, "
        f"clean modern layout, high-end commercial aesthetic."
    )
