"""Task CRUD API endpoints."""

from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import desc
from ..db import get_db
from ..models import Task, TaskAsset, PlatformAccount, PublishRecord, TASK_TYPES
from ..schemas import (
    TaskCreate, TaskUpdate, TaskResponse, QueueStats,
    PublishRequest, PublishRecordResponse,
)

router = APIRouter(prefix="/api/tasks", tags=["tasks"])


def _task_to_response(db: Session, task: Task) -> TaskResponse:
    assets = db.query(TaskAsset).filter(TaskAsset.task_id == task.id).all()
    d = task.to_dict()
    d["assets"] = [a.to_dict() for a in assets]
    return TaskResponse(**d)


@router.get("", response_model=list[TaskResponse])
def list_tasks(
    status: str | None = Query(default=None),
    task_type: str | None = Query(default=None),
    campaign_id: str | None = Query(default=None),
    limit: int = Query(default=50, le=200),
    db: Session = Depends(get_db),
):
    q = db.query(Task)
    if status:
        q = q.filter(Task.status == status)
    if task_type:
        q = q.filter(Task.task_type == task_type)
    if campaign_id:
        q = q.filter(Task.campaign_id == campaign_id)
    tasks = q.order_by(desc(Task.created_at)).limit(limit).all()
    return [_task_to_response(db, t) for t in tasks]


@router.get("/{task_id}", response_model=TaskResponse)
def get_task(task_id: str, db: Session = Depends(get_db)):
    task = db.query(Task).filter(Task.id == task_id).first()
    if not task:
        raise HTTPException(404, "Task not found")
    return _task_to_response(db, task)


@router.patch("/{task_id}", response_model=TaskResponse)
def update_task(task_id: str, body: TaskUpdate, db: Session = Depends(get_db)):
    task = db.query(Task).filter(Task.id == task_id).first()
    if not task:
        raise HTTPException(404, "Task not found")
    for k, v in body.model_dump(exclude_unset=True).items():
        setattr(task, k, v)
    db.commit()
    db.refresh(task)
    return _task_to_response(db, task)


@router.delete("/{task_id}", status_code=204)
def delete_task(task_id: str, db: Session = Depends(get_db)):
    task = db.query(Task).filter(Task.id == task_id).first()
    if not task:
        raise HTTPException(404, "Task not found")
    db.query(TaskAsset).filter(TaskAsset.task_id == task_id).delete()
    db.delete(task)
    db.commit()


@router.post("/{task_id}/retry", response_model=TaskResponse)
def retry_task(task_id: str, db: Session = Depends(get_db)):
    task = db.query(Task).filter(Task.id == task_id).first()
    if not task:
        raise HTTPException(404, "Task not found")
    if task.status != "failed":
        raise HTTPException(400, "Only failed tasks can be retried")
    task.status = "queued"
    task.error = ""
    task.progress_pct = 0
    db.commit()
    db.refresh(task)
    return _task_to_response(db, task)


# ── Publishing ──

@router.post("/{task_id}/publish", response_model=PublishRecordResponse)
def publish_task(
    task_id: str,
    body: PublishRequest,
    db: Session = Depends(get_db),
):
    """Publish a task's content to a platform."""
    task = db.query(Task).filter(Task.id == task_id).first()
    if not task:
        raise HTTPException(404, "Task not found")
    if task.status != "ready":
        raise HTTPException(400, f"Task must be 'ready' to publish, current: {task.status}")

    account = db.query(PlatformAccount).filter(PlatformAccount.id == body.account_id).first()
    if not account:
        raise HTTPException(404, "Account not found")
    if account.platform != body.platform:
        raise HTTPException(400, f"Account platform mismatch: account={account.platform}, request={body.platform}")

    assets = db.query(TaskAsset).filter(TaskAsset.task_id == task_id).all()

    # Create publish record
    record = PublishRecord(
        task_id=task_id,
        platform=body.platform,
        account_id=account.id,
        status="publishing",
    )
    db.add(record)
    task.publish_status = "publishing"
    db.commit()
    db.refresh(record)

    # Run the publisher (blocking — frontend should handle long response)
    from ..services.publisher import publish
    result = publish(task, body.platform, account.auth_state_path, assets)

    # Update record
    record.status = result["status"]
    record.message = result.get("message", "")
    record.published_url = result.get("url", "")
    if result["status"] == "published":
        record.published_at = datetime.now(timezone.utc)
        task.publish_status = "published"
    else:
        task.publish_status = "failed"
    account.last_used_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(record)
    return PublishRecordResponse(**record.to_dict())


@router.get("/{task_id}/publish-records", response_model=list[PublishRecordResponse])
def list_publish_records(task_id: str, db: Session = Depends(get_db)):
    records = db.query(PublishRecord).filter(PublishRecord.task_id == task_id).all()
    return [PublishRecordResponse(**r.to_dict()) for r in records]


@router.get("/stats/queue", response_model=QueueStats)
def queue_stats(db: Session = Depends(get_db)):
    from ..config import settings
    counts = {}
    for s in ["queued", "processing", "ready", "failed"]:
        counts[s] = db.query(Task).filter(Task.status == s).count()
    total = db.query(Task).count()
    return QueueStats(
        queued=counts["queued"],
        processing=counts["processing"],
        ready=counts["ready"],
        failed=counts["failed"],
        total=total,
        worker_concurrency=settings.worker_concurrency,
    )
