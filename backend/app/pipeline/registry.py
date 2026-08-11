"""Stage registry: maps task types to their ordered stage sequences.

Each task type registers a list of stages. The orchestrator looks up the
stage list by task_type and executes them in order.

A stage is a callable: (db, task, task_dir, ctx) -> None
It mutates ctx (a dict carrying intermediate results between stages) and
updates task fields via _update_task().
"""

from . import (
    image_optimizer,
    brief_builder,
    storyboard_gen,
    video_gen,
    copy_writer,
    whitebg_gen,
    detailpage_gen,
    xhs_image_gen,
    poster_gen,
)


# ── Stage definitions ──
# Each stage function takes (db, task, task_dir, ctx, update_fn, add_asset_fn)
# and returns None (mutating ctx and task via helpers).

def stage_image_optimize(db, task, task_dir, ctx, update, add_asset):
    """Shared Stage 1: analyze product image, generate optimized close-up."""
    update(status="image_optimizing", detail="分析产品图片", pct=5)
    campaign = ctx.get("campaign")
    if campaign:
        task._campaign_selling_points = campaign.selling_points
    result = image_optimizer.run(task, task_dir)
    ctx["analysis"] = result["analysis"]
    ctx["optimized_image"] = result["optimized_image"]
    task.set_json("analysis", result["analysis"])
    add_asset("optimized_image", "product", file_path=result["optimized_image"])
    update(detail="产品图片优化完成", pct=15)


def stage_scripting(db, task, task_dir, ctx, update, add_asset):
    """Shared Stage 2: build creative brief and storyboard (for types that need it)."""
    update(status="scripting", detail="生成创意脚本", pct=20)
    campaign = ctx.get("campaign")
    analysis = ctx["analysis"]

    category = (campaign.category if campaign else "") or analysis.get("category", "") or brief_builder.infer_category(campaign.selling_points if campaign else "")
    platform = (campaign.platforms.split(",")[0].strip() if campaign and campaign.platforms else "xiaohongshu")
    audience = (campaign.audience if campaign else "") or analysis.get("audience", "")
    tone = campaign.tone if campaign else ""
    description = (campaign.selling_points if campaign else "") or analysis.get("summary", "")

    brief = brief_builder.build_brief(
        description=description,
        category=category,
        audience=audience,
        platform=platform,
        tone=tone,
        ratio=task.ratio,
        analysis=analysis,
    )
    brief["segment_duration"] = task.segment_duration
    storyboard = brief_builder.build_storyboard(brief, total_duration=task.segment_duration)
    task.set_json("brief", brief)
    task.set_json("storyboard", storyboard)
    ctx["brief"] = brief
    ctx["storyboard"] = storyboard
    ctx["category"] = category
    update(detail="创意脚本完成", pct=30)


def stage_storyboard(db, task, task_dir, ctx, update, add_asset):
    """Video-only Stage 3: generate storyboard sheet."""
    update(status="storyboard_generating", detail="生成分镜表", pct=35)
    result = storyboard_gen.run(task, task_dir, ctx["brief"], ctx["storyboard"], ctx["optimized_image"])
    add_asset("storyboard_sheet", "storyboard", file_path=result["storyboard_sheet"])
    ctx["storyboard_sheet"] = result["storyboard_sheet"]
    update(detail="分镜表完成", pct=45)


def stage_video_gen(db, task, task_dir, ctx, update, add_asset):
    """Video-only Stage 4: generate video via Seedance."""
    update(status="video_generating", detail="AI视频生成中（最长几分钟）", pct=50)
    result = video_gen.run(
        task, task_dir, ctx["brief"], ctx["storyboard"],
        ctx["optimized_image"], ctx["storyboard_sheet"],
    )
    add_asset("final_video", "final", file_path=result["final_video"], remote_url=result.get("video_url", ""))
    update(detail="视频生成完成", pct=85)


def stage_copy_writing(db, task, task_dir, ctx, update, add_asset):
    """Shared Stage: generate platform-specific copy."""
    update(status="copy_writing", detail="生成平台文案", pct=88)
    campaign = ctx.get("campaign")
    # Temporarily set fields copy_writer expects on task
    if campaign:
        task._campaign_platforms = campaign.platforms
        task._campaign_selling_points = campaign.selling_points
    result = copy_writer.run(task, ctx["analysis"], ctx["brief"], ctx["storyboard"])
    task.set_json("platform_copy", result)
    update(detail="平台文案完成", pct=95)


def stage_whitebg(db, task, task_dir, ctx, update, add_asset):
    """White-background image generation."""
    update(status="image_generating", detail="生成白底主图", pct=30)
    result = whitebg_gen.run(task, task_dir, ctx["analysis"], ctx["optimized_image"])
    add_asset("whitebg_image", "whitebg", file_path=result["whitebg_image"])
    update(detail="白底主图完成", pct=90)


def stage_detail_page(db, task, task_dir, ctx, update, add_asset):
    """Detail page section images generation."""
    update(status="image_generating", detail="生成详情页", pct=35)
    result = detailpage_gen.run(task, task_dir, ctx["analysis"], ctx["brief"], ctx["optimized_image"])
    for section in result["detail_sections"]:
        add_asset("detail_page_section", section.get("title", f"section-{section['section_id']}"),
                  file_path=section["file_path"])
    update(detail="详情页生成完成", pct=90)


def stage_xhs_images(db, task, task_dir, ctx, update, add_asset):
    """Xiaohongshu image-text note generation."""
    update(status="image_generating", detail="生成小红书图文", pct=35)
    result = xhs_image_gen.run(task, task_dir, ctx["analysis"], ctx["brief"], ctx["optimized_image"])
    for img in result["xhs_images"]:
        add_asset("xhs_image", f"xhs-{img['image_id']}", file_path=img["file_path"])
    # Merge platform copy
    existing = task.get_json("platform_copy")
    existing.update(result["platform_copy"])
    task.set_json("platform_copy", existing)
    update(detail="小红书图文完成", pct=90)


def stage_poster(db, task, task_dir, ctx, update, add_asset):
    """WeChat poster generation."""
    update(status="image_generating", detail="生成朋友圈海报", pct=35)
    result = poster_gen.run(task, task_dir, ctx["analysis"], ctx["brief"], ctx["optimized_image"])
    add_asset("poster", "wechat-poster", file_path=result["poster_image"])
    # Merge platform copy
    existing = task.get_json("platform_copy")
    existing.update(result["platform_copy"])
    task.set_json("platform_copy", existing)
    update(detail="朋友圈海报完成", pct=90)


# ── Registry: task_type → ordered stages ──

TASK_STAGES: dict[str, list] = {
    "video": [
        stage_image_optimize,
        stage_scripting,
        stage_storyboard,
        stage_video_gen,
        stage_copy_writing,
    ],
    "whitebg": [
        stage_image_optimize,
        stage_whitebg,
    ],
    "detail_page": [
        stage_image_optimize,
        stage_scripting,
        stage_detail_page,
    ],
    "xhs_image": [
        stage_image_optimize,
        stage_scripting,
        stage_xhs_images,
    ],
    "poster": [
        stage_image_optimize,
        stage_scripting,
        stage_poster,
    ],
}
