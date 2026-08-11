"""Stage 3: Generate a single storyboard sheet (6-panel grid).

Replaces the old keyframe_gen.py. Instead of two isolated keyframes, we now
generate ONE multi-panel storyboard image. The storyboard is passed to
Seedance as a reference_image so it can follow the beat sequence.

The optimized product image (from Stage 1) is used as a reference_image so
the product's appearance stays consistent across all panels.
"""

from pathlib import Path
from . import brief_builder
from ..services import image_gen


def run(task, task_dir: Path, brief: dict, storyboard: dict, optimized_image: str) -> dict:
    """Generate one storyboard sheet using the optimized product image as reference.

    Returns {"storyboard_sheet": <path>}.
    """
    storyboard_dir = task_dir / "storyboard"
    storyboard_dir.mkdir(parents=True, exist_ok=True)

    prompt = brief_builder.build_storyboard_prompt(brief, storyboard)
    out_path = storyboard_dir / "storyboard-sheet.png"

    image_gen.generate_image(
        prompt=prompt,
        out_path=str(out_path),
        size="storyboard",  # 3K 1:1 large canvas for multi-panel layout
        reference_image=optimized_image,  # keep product consistent across panels
    )

    return {"storyboard_sheet": str(out_path)}
