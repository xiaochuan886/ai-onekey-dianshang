"""Stage: Generate white-background main product image (800×800px, 1:1).

Uses Seedream with reference_image to preserve product appearance.
Output: TaskAsset(type="whitebg_image")
"""

from pathlib import Path
from ..services import image_gen
from .prompts import whitebg as whitebg_prompts


def run(task, task_dir: Path, analysis: dict, optimized_image: str) -> dict:
    """Generate a marketplace-compliant white-background product image."""
    prompt = whitebg_prompts.build_whitebg_prompt(analysis)
    out_path = task_dir / "whitebg-main.png"

    image_gen.generate_image(
        prompt=prompt,
        out_path=str(out_path),
        size="1:1",
        reference_image=optimized_image,  # use optimized image as consistency anchor
    )

    return {"whitebg_image": str(out_path)}
