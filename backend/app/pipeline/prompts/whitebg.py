"""Prompt builders for white-background main product images.

Platform specs (from research):
  - Size: 800×800px (1:1), high-res 1200×1200px recommended
  - Pure white background (#FFFFFF)
  - No watermark, no text, no logos, no models
  - Product centered, fully visible, sharp focus
  - Used for: Taobao/Tmall/JD/PDD main image, search results, activity slots
"""


def build_whitebg_prompt(analysis: dict) -> str:
    """Build a Seedream prompt for generating a compliant white-background product image."""
    product_name = analysis.get("product_name", "this product")
    features = analysis.get("key_visual_features", [])
    has_packaging = analysis.get("has_packaging", False)
    packaging_summary = analysis.get("packaging_summary", "")

    feature_text = ", ".join(features[:5]) if features else "all visible details"

    # Preserve packaging appearance if the product has packaging
    packaging_instruction = ""
    if has_packaging and packaging_summary:
        packaging_instruction = (
            f"\n\nCRITICAL: Preserve the exact packaging appearance: {packaging_summary}. "
            f"Keep all packaging text, labels, colors and shapes identical to the reference image. "
            f"Do not add, remove, or modify any packaging elements."
        )

    return (
        f"Professional e-commerce product photography of {product_name}.\n\n"
        f"REQUIREMENTS (strict compliance for marketplace white-background image):\n"
        f"- Pure white background (#FFFFFF), absolutely seamless\n"
        f"- Product centered, filling approximately 60-70% of the frame\n"
        f"- Even, soft studio lighting from multiple angles — no harsh shadows\n"
        f"- Sharp focus on all product details\n"
        f"- NO text overlay, NO watermark, NO logos beyond original packaging\n"
        f"- NO models, NO human hands, NO props or decorations\n"
        f"- NO colored backgrounds, NO gradients, NO scene setups\n\n"
        f"Preserve these product features from the reference: {feature_text}."
        f"{packaging_instruction}\n\n"
        f"Output: clean catalog-style product photo on pure white, "
        f"ready for Taobao/JD/PDD main image slot."
    )
