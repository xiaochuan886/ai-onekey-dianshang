"""Stage 3: Generate keyframe images from the creative brief.

With single-segment video generation, we only need 2 keyframes:
  - start frame (used as Seedance's first-frame reference)
  - end frame (visual direction guide, saved for reference)
"""

from pathlib import Path
from . import brief_builder
from ..services import image_gen


def run(task, task_dir: Path, brief: dict, storyboard: dict) -> dict:
    keyframe_dir = task_dir / "keyframes"
    keyframe_dir.mkdir(parents=True, exist_ok=True)

    paths = {}
    # Only generate the keyframes we actually need
    for key in ["seg1-start", "seg2-end"]:
        prompt = brief_builder.build_keyframe_prompt(brief, storyboard, key)
        out_path = keyframe_dir / f"{key}.png"
        image_gen.generate_image(
            prompt=prompt,
            out_path=str(out_path),
            size=task.ratio,
        )
        paths[key] = str(out_path)

    return {"keyframes": paths}
