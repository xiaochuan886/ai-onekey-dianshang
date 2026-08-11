"""Stage: Generate Xiaohongshu image-text note images.

Generates 3-6 images (3:4 portrait) for a Xiaohongshu 种草 note,
plus the note's title, body copy and tags.

Output: multiple TaskAssets(type="xhs_image") + platform_copy
"""

from pathlib import Path
from ..services import llm, image_gen
from .prompts import xhs as xhs_prompts

DEFAULT_IMAGE_COUNT = 4


def run(task, task_dir: Path, analysis: dict, brief: dict, optimized_image: str) -> dict:
    """Generate Xiaohongshu note images and copy."""
    xhs_dir = task_dir / "xhs-images"
    xhs_dir.mkdir(parents=True, exist_ok=True)

    # Step 1: LLM plans the note structure
    script = llm.chat_json(
        xhs_prompts.XHS_SCRIPT_SYSTEM,
        xhs_prompts.build_xhs_script_prompt(analysis, brief, DEFAULT_IMAGE_COUNT),
        temperature=0.85,
        max_tokens=2500,
    )

    images_spec = script.get("images", [])
    if not images_spec:
        raise RuntimeError("LLM returned no Xiaohongshu images")

    # Step 2: Generate each image
    image_paths = []
    for img_spec in images_spec:
        iid = img_spec.get("image_id", len(image_paths) + 1)
        prompt = xhs_prompts.build_xhs_image_prompt(img_spec, analysis)
        out_path = xhs_dir / f"xhs-{iid}.png"

        image_gen.generate_image(
            prompt=prompt,
            out_path=str(out_path),
            size="3:4",  # Xiaohongshu portrait
            reference_image=optimized_image,
        )
        image_paths.append({
            "image_id": iid,
            "role": img_spec.get("role", ""),
            "caption": img_spec.get("caption", ""),
            "file_path": str(out_path),
        })

    # Step 3: Build platform copy
    platform_copy = {
        "title": script.get("title", ""),
        "body": script.get("body", ""),
        "tags": script.get("tags", []),
        "images": image_paths,
    }

    return {
        "xhs_images": image_paths,
        "image_count": len(image_paths),
        "platform_copy": {"xiaohongshu": platform_copy},
    }
