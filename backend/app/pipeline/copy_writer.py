"""Stage 6: Generate platform-specific publishing copy."""

import json
from ..services import llm

COPY_SYSTEM = (
    "You are an expert e-commerce social media copywriter. "
    "You write native, conversion-optimized copy for Chinese social platforms. "
    "Always respond in Chinese."
)

COPY_PROMPT_TEMPLATE = """\
Based on this product analysis and creative brief, write publishing copy for these platforms: {platforms}

Product analysis:
{analysis}

Creative brief:
{brief}

Storyboard:
{storyboard}

Return strict JSON with this structure:
{{
  "xiaohongshu": {{
    "title": "catchy title under 20 chars, no hashtags",
    "body": "3-5 sentence body with emoji, personal recommendation tone, natural and authentic",
    "tags": ["tag1", "tag2", "tag3", "tag4", "tag5"]
  }},
  "douyin": {{
    "title": "short hook first line under 15 chars",
    "body": "2-3 sentence body, punchy and energetic",
    "tags": ["tag1", "tag2", "tag3"]
  }},
  "taobao": {{
    "title": "product title with keywords, under 30 chars",
    "body": "3-4 bullet points of key selling features",
    "tags": ["search keyword 1", "search keyword 2", "search keyword 3"]
  }}
}}

Rules:
- Only include platforms listed above
- Content must feel native to each platform, not templated
- Highlight different selling points across platforms when possible
- Use natural Chinese, not translated English
"""


def run(task, analysis: dict, brief: dict, storyboard: dict) -> dict:
    """Generate platform-specific copy for all requested platforms."""
    # Platforms may come from campaign context (set by registry) or fallback
    platforms_str = getattr(task, "_campaign_platforms", "") or ""
    platforms = [p.strip() for p in platforms_str.split(",") if p.strip()]
    if not platforms:
        platforms = ["xiaohongshu", "douyin", "taobao"]

    prompt = COPY_PROMPT_TEMPLATE.format(
        platforms=", ".join(platforms),
        analysis=json.dumps(analysis, ensure_ascii=False, indent=2),
        brief=json.dumps(brief, ensure_ascii=False, indent=2),
        storyboard=json.dumps(storyboard, ensure_ascii=False, indent=2),
    )

    result = llm.chat_json(COPY_SYSTEM, prompt, temperature=0.85, max_tokens=2048)

    # Filter to only requested platforms
    return {k: v for k, v in result.items() if k in platforms}
