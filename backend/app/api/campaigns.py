"""Campaign CRUD + task spawning API endpoints."""

import uuid
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import desc
from ..db import get_db
from ..models import Campaign, Task, TASK_TYPES
from ..schemas import (
    CampaignCreate, CampaignUpdate, CampaignResponse,
    TaskCreate, TaskResponse, BatchTaskCreate,
)

router = APIRouter(prefix="/api/campaigns", tags=["campaigns"])


def _campaign_to_response(db: Session, campaign: Campaign) -> CampaignResponse:
    tasks = db.query(Task).filter(Task.campaign_id == campaign.id).all()
    d = campaign.to_dict()
    d["tasks"] = [
        TaskResponse(
            **{**t.to_dict(), "assets": [a.to_dict() for a in db.query(Task).filter(Task.id == t.id).first().__class__.__table__.columns.keys()]},
        ) if False else _task_to_response(db, t)
        for t in tasks
    ]
    return CampaignResponse(**d)


def _task_to_response(db: Session, task: Task) -> TaskResponse:
    from ..models import TaskAsset
    assets = db.query(TaskAsset).filter(TaskAsset.task_id == task.id).all()
    d = task.to_dict()
    d["assets"] = [a.to_dict() for a in assets]
    return TaskResponse(**d)


# ── Campaign CRUD ──

@router.get("", response_model=list[CampaignResponse])
def list_campaigns(
    limit: int = 50,
    db: Session = Depends(get_db),
):
    campaigns = db.query(Campaign).order_by(desc(Campaign.created_at)).limit(limit).all()
    return [_campaign_to_response(db, c) for c in campaigns]


@router.post("", response_model=CampaignResponse, status_code=201)
def create_campaign(body: CampaignCreate, db: Session = Depends(get_db)):
    campaign = Campaign(id=uuid.uuid4().hex[:12], status="draft", **body.model_dump())
    db.add(campaign)
    db.commit()
    db.refresh(campaign)
    return _campaign_to_response(db, campaign)


@router.get("/{campaign_id}", response_model=CampaignResponse)
def get_campaign(campaign_id: str, db: Session = Depends(get_db)):
    campaign = db.query(Campaign).filter(Campaign.id == campaign_id).first()
    if not campaign:
        raise HTTPException(404, "Campaign not found")
    return _campaign_to_response(db, campaign)


@router.patch("/{campaign_id}", response_model=CampaignResponse)
def update_campaign(campaign_id: str, body: CampaignUpdate, db: Session = Depends(get_db)):
    campaign = db.query(Campaign).filter(Campaign.id == campaign_id).first()
    if not campaign:
        raise HTTPException(404, "Campaign not found")
    for k, v in body.model_dump(exclude_unset=True).items():
        setattr(campaign, k, v)
    db.commit()
    db.refresh(campaign)
    return _campaign_to_response(db, campaign)


@router.delete("/{campaign_id}", status_code=204)
def delete_campaign(campaign_id: str, db: Session = Depends(get_db)):
    campaign = db.query(Campaign).filter(Campaign.id == campaign_id).first()
    if not campaign:
        raise HTTPException(404, "Campaign not found")
    # Cascade: delete tasks and their assets
    tasks = db.query(Task).filter(Task.campaign_id == campaign_id).all()
    from ..models import TaskAsset
    for t in tasks:
        db.query(TaskAsset).filter(TaskAsset.task_id == t.id).delete()
        db.delete(t)
    db.delete(campaign)
    db.commit()


# ── Task spawning under a campaign ──

@router.post("/{campaign_id}/tasks", response_model=TaskResponse, status_code=201)
def create_task_for_campaign(
    campaign_id: str,
    body: TaskCreate,
    db: Session = Depends(get_db),
):
    campaign = db.query(Campaign).filter(Campaign.id == campaign_id).first()
    if not campaign:
        raise HTTPException(404, "Campaign not found")
    if not campaign.source_image_path:
        raise HTTPException(400, "Campaign has no source image. Upload an image first.")
    if body.task_type not in TASK_TYPES:
        raise HTTPException(400, f"Invalid task_type. Must be one of: {TASK_TYPES}")

    task = Task(
        id=uuid.uuid4().hex[:12],
        campaign_id=campaign_id,
        task_type=body.task_type,
        ratio=body.ratio,
        segment_duration=body.segment_duration,
        priority=body.priority,
        status="queued",
    )
    db.add(task)
    db.commit()
    db.refresh(task)
    return _task_to_response(db, task)


@router.post("/{campaign_id}/tasks/batch", response_model=list[TaskResponse], status_code=201)
def create_batch_tasks(
    campaign_id: str,
    body: BatchTaskCreate,
    db: Session = Depends(get_db),
):
    """Create multiple task types under one campaign (one-click generate all)."""
    campaign = db.query(Campaign).filter(Campaign.id == campaign_id).first()
    if not campaign:
        raise HTTPException(404, "Campaign not found")
    if not campaign.source_image_path:
        raise HTTPException(400, "Campaign has no source image. Upload an image first.")

    created = []
    for tt in body.task_types:
        if tt not in TASK_TYPES:
            raise HTTPException(400, f"Invalid task_type: {tt}. Must be one of: {TASK_TYPES}")
        # Default ratio per type
        default_ratio = "1:1" if tt == "whitebg" else "3:4" if tt == "xhs_image" else "9:16"
        task = Task(
            id=uuid.uuid4().hex[:12],
            campaign_id=campaign_id,
            task_type=tt,
            ratio=default_ratio,
            status="queued",
        )
        db.add(task)
        created.append(task)
    db.commit()
    for t in created:
        db.refresh(t)
    return [_task_to_response(db, t) for t in created]


@router.get("/{campaign_id}/tasks", response_model=list[TaskResponse])
def list_campaign_tasks(campaign_id: str, db: Session = Depends(get_db)):
    tasks = db.query(Task).filter(Task.campaign_id == campaign_id).all()
    return [_task_to_response(db, t) for t in tasks]
