"""Pipeline orchestrator: runs stages for a single task based on its task_type.

Uses the stage registry (registry.TASK_STAGES) to look up the ordered
stage sequence for the task's type, then executes each stage in order.
"""

import json
import traceback
from datetime import datetime, timezone
from pathlib import Path

from ..config import settings
from ..models import Task, TaskAsset, Campaign, FINAL_STATUS, FAILED_STATUS
from . import registry


def _update_task(db, task, *, status=None, detail="", pct=None, **fields):
    if status:
        task.status = status
    if detail:
        task.current_stage_detail = detail
    if pct is not None:
        task.progress_pct = pct
    for k, v in fields.items():
        setattr(task, k, v)
    task.updated_at = datetime.now(timezone.utc)
    db.commit()


def _add_asset(db, task_id, asset_type, label, file_path="", remote_url=""):
    asset = TaskAsset(
        task_id=task_id,
        asset_type=asset_type,
        label=label,
        file_path=file_path,
        remote_url=remote_url,
    )
    db.add(asset)
    db.commit()


def run_task(db, task: Task):
    """Execute the full pipeline for a single task, driven by the stage registry."""
    task_dir = settings.media_dir / task.id
    task_dir.mkdir(parents=True, exist_ok=True)

    stages = registry.TASK_STAGES.get(task.task_type)
    if not stages:
        _update_task(
            db, task,
            status=FAILED_STATUS,
            detail=f"Unknown task type: {task.task_type}",
            error=f"No stages registered for task_type='{task.task_type}'",
            completed_at=datetime.now(timezone.utc),
        )
        return

    # Load the parent campaign for context
    campaign = db.query(Campaign).filter(Campaign.id == task.campaign_id).first() if task.campaign_id else None

    # Copy source image into task dir (image_optimizer expects it there)
    if campaign and campaign.source_image_filename:
        campaign_dir = settings.media_dir / "campaigns" / campaign.id
        src = campaign_dir / campaign.source_image_filename
        if src.exists():
            dest = task_dir / campaign.source_image_filename
            if not dest.exists():
                dest.write_bytes(src.read_bytes())
            task.source_image_filename = campaign.source_image_filename

    # Context dict carries intermediate results between stages
    ctx = {
        "campaign": campaign,
        "analysis": {},
        "brief": {},
        "storyboard": {},
        "optimized_image": "",
    }

    try:
        for stage_fn in stages:
            stage_fn(
                db=db,
                task=task,
                task_dir=task_dir,
                ctx=ctx,
                update=lambda **kw: _update_task(db, task, **kw),
                add_asset=lambda at, label, file_path="", remote_url="": _add_asset(
                    db, task.id, at, label, file_path, remote_url
                ),
            )

        # Save campaign report
        report = {
            "task_id": task.id,
            "task_type": task.task_type,
            "campaign_id": task.campaign_id,
            "analysis": ctx.get("analysis", {}),
            "brief": ctx.get("brief", {}),
            "storyboard": ctx.get("storyboard", {}),
            "platform_copy": task.get_json("platform_copy"),
        }
        (task_dir / "campaign-report.json").write_text(
            json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
        )

        _update_task(
            db, task,
            status=FINAL_STATUS,
            detail="全部阶段完成",
            pct=100,
            completed_at=datetime.now(timezone.utc),
        )

    except Exception as exc:
        err_msg = f"{type(exc).__name__}: {exc}"
        err_trace = traceback.format_exc()
        _update_task(
            db, task,
            status=FAILED_STATUS,
            detail=f"失败于: {task.status}",
            pct=task.progress_pct,
            error=f"{err_msg}\n{err_trace}",
            completed_at=datetime.now(timezone.utc),
        )
