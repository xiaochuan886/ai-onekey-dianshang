"""Stage 1: Analyze product image with vision, then generate optimized close-ups."""

import json
from pathlib import Path
from ..services import llm, image_gen
from ..config import settings

VISION_SYSTEM = (
    "You are a product photography analyst for e-commerce marketing. "
    "Analyze the product image and return strict JSON."
)

VISION_PROMPT = """\
Analyze this product image for e-commerce video production. Return JSON with these fields:
{
  "product_name": "product name (infer from image/label/packaging)",
  "category": "one of: beauty, skincare, cosmetics, jewelry, luxury, food, drink, electronics, home, fashion, product",
  "summary": "1-2 sentence product summary suitable for video scripting",
  "audience": "likely target audience",
  "selling_points": ["key selling point 1", "key selling point 2", ...],
  "has_packaging": true/false (only true if packaging body is clearly visible),
  "packaging_summary": "description of visible packaging, empty string if none",
  "key_visual_features": ["distinctive visual features that must be preserved in regeneration"],
  "background_description": "what's in the current background",
  "optimization_prompt": "a detailed text-to-image prompt to regenerate this product as a clean studio close-up: pure white/neutral background, professional lighting, no distractions, all key features preserved, no text unless on original packaging"
}
"""


def run(task, task_dir: Path) -> dict:
    """Analyze the source image and generate an optimized product close-up.

    The source image is expected to be in task_dir (copied by orchestrator
    from the parent campaign's source image).

    Returns the analysis dict and saves the optimized image.
    """
    # Find the source image in task_dir (orchestrator copies it here)
    source_candidates = list(task_dir.glob("source.*"))
    if not source_candidates:
        raise FileNotFoundError(f"No source image found in {task_dir}")
    source_path = source_candidates[0]

    # Step 1: Vision analysis
    analysis = llm.vision_chat_json(
        VISION_SYSTEM,
        VISION_PROMPT,
        str(source_path),
        temperature=0.3,
    )

    # Enrich with selling points from campaign context (set by orchestrator)
    selling_points = getattr(task, "_campaign_selling_points", "") or ""
    if selling_points and not analysis.get("selling_points"):
        analysis["selling_points"] = [s.strip() for s in selling_points.split("\n") if s.strip()]

    # Step 2: Generate optimized product image
    opt_prompt = analysis.get("optimization_prompt", "")
    if not opt_prompt:
        opt_prompt = (
            f"Professional e-commerce product photography of {analysis.get('product_name', 'this product')}, "
            f"clean studio close-up, soft diffused lighting, pure white background, "
            f"no distractions, sharp focus on product details, commercial quality. "
            f"Preserve these features: {', '.join(analysis.get('key_visual_features', []))}"
        )

    optimized_path = task_dir / "optimized_product.png"
    image_gen.generate_image(
        prompt=opt_prompt,
        out_path=str(optimized_path),
        size=task.ratio,
        reference_image=str(source_path),  # keep product appearance anchored to the original
    )

    return {
        "analysis": analysis,
        "optimized_image": str(optimized_path),
    }
