"""Stage: Generate product detail page section images.

Generates multiple section images (750px wide each) that can be stacked
vertically to form a complete product detail page (详情页).

Output: multiple TaskAssets(type="detail_page_section")
"""

from pathlib import Path
from ..services import llm, image_gen
from .prompts import detailpage as dp_prompts

DEFAULT_SECTION_COUNT = 5


def run(task, task_dir: Path, analysis: dict, brief: dict, optimized_image: str) -> dict:
    """Generate detail page sections via LLM planning + Seedream image gen."""
    detail_dir = task_dir / "detail-page"
    detail_dir.mkdir(parents=True, exist_ok=True)

    # Step 1: LLM designs the detail page structure
    script = llm.chat_json(
        dp_prompts.DETAIL_PAGE_SYSTEM,
        dp_prompts.build_detailpage_script_prompt(analysis, brief, DEFAULT_SECTION_COUNT),
        temperature=0.7,
        max_tokens=3000,
    )

    sections = script.get("sections", [])
    if not sections:
        raise RuntimeError("LLM returned no detail page sections")

    # Step 2: Generate each section image
    section_paths = []
    for section in sections:
        sid = section.get("section_id", len(section_paths) + 1)
        prompt = dp_prompts.build_detailpage_section_prompt(section, analysis)
        out_path = detail_dir / f"section-{sid}.png"

        image_gen.generate_image(
            prompt=prompt,
            out_path=str(out_path),
            size="detail_page",  # 750px wide vertical
            reference_image=optimized_image,
        )
        section_paths.append({
            "section_id": sid,
            "title": section.get("title", ""),
            "copy": section.get("copy", ""),
            "file_path": str(out_path),
        })

    return {
        "detail_sections": section_paths,
        "section_count": len(section_paths),
        "script": script,
    }
