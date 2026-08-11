"""Stage: Generate WeChat Moments / group chat marketing poster.

Generates a vertical poster (9:16, 1080×1920px) with product hero shot
and space for text overlay.

Output: TaskAsset(type="poster") + platform_copy
"""

from pathlib import Path
from ..services import llm, image_gen
from .prompts import poster as poster_prompts


def run(task, task_dir: Path, analysis: dict, brief: dict, optimized_image: str) -> dict:
    """Generate marketing poster image and copy."""
    poster_dir = task_dir / "poster"
    poster_dir.mkdir(parents=True, exist_ok=True)

    # Step 1: LLM designs the poster content
    script = llm.chat_json(
        poster_prompts.POSTER_SYSTEM,
        poster_prompts.build_poster_script_prompt(analysis, brief),
        temperature=0.8,
        max_tokens=1500,
    )

    # Step 2: Generate poster image
    prompt = poster_prompts.build_poster_image_prompt(script, analysis)
    out_path = poster_dir / "wechat-poster.png"

    image_gen.generate_image(
        prompt=prompt,
        out_path=str(out_path),
        size=task.ratio if task.ratio in ("9:16", "1:1") else "9:16",
        reference_image=optimized_image,
    )

    # Step 3: Build platform copy
    platform_copy = {
        "headline": script.get("headline", ""),
        "subheadline": script.get("subheadline", ""),
        "selling_points": script.get("selling_points", []),
        "cta": script.get("cta", ""),
    }

    return {
        "poster_image": str(out_path),
        "platform_copy": {"wechat_moments": platform_copy},
    }
