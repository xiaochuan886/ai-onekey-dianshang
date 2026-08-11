"""Stage 4: Generate video via Seedance 2.0 with storyboard reference.

Seedance 2.0 reference-image mode: pass the storyboard sheet (@图片1) and
the optimized product image (@图片2) as reference_image roles. The prompt
tells Seedance to follow the storyboard panels left-to-right, top-to-bottom.

NOTE: first_frame/last_frame roles CANNOT be mixed with reference_image on
Seedance 2.0 fast, so we use reference_image exclusively.
"""

from pathlib import Path
from ..services import video as video_svc
from . import brief_builder


def run(task, task_dir: Path, brief: dict, storyboard: dict,
        optimized_image: str, storyboard_sheet: str) -> dict:
    """Generate a single video using storyboard + product references."""
    campaign_dir = task_dir / "campaign"
    campaign_dir.mkdir(parents=True, exist_ok=True)

    # segment_duration is now the TOTAL video length (default 15s, Seedance max)
    duration = task.segment_duration
    prompt = brief_builder.build_video_prompt(brief, storyboard)

    # All references use reference_image role (cannot mix with first/last frame).
    # @图片1 = storyboard sheet (visual choreography)
    # @图片2 = optimized product image (appearance anchor)
    references = [
        (storyboard_sheet, "reference_image"),
        (optimized_image, "reference_image"),
    ]

    video_url = video_svc.generate_video(
        prompt=prompt,
        references=references,
        ratio=task.ratio,
        duration=duration,
    )

    # Download for local access
    import urllib.request
    final_name = f"final-campaign-{task.ratio.replace(':', 'x')}.mp4"
    final_path = campaign_dir / final_name
    urllib.request.urlretrieve(video_url, final_path)

    return {
        "video_url": video_url,
        "final_video": str(final_path),
        "duration": duration,
        "prompt": prompt,
    }
