"""File upload/download API endpoints."""

import shutil
from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from ..db import get_db
from ..models import Task, TaskAsset, Campaign
from ..config import settings

router = APIRouter(prefix="/api/files", tags=["files"])

ALLOWED_IMAGE_TYPES = {"image/jpeg", "image/png", "image/webp", "image/jpg"}


# ── Campaign source image upload ──

@router.post("/campaigns/{campaign_id}/upload")
async def upload_campaign_image(
    campaign_id: str,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    """Upload a source product image for a campaign."""
    campaign = db.query(Campaign).filter(Campaign.id == campaign_id).first()
    if not campaign:
        raise HTTPException(404, "Campaign not found")

    if file.content_type not in ALLOWED_IMAGE_TYPES:
        raise HTTPException(400, f"Unsupported file type: {file.content_type}")

    campaign_dir = settings.media_dir / "campaigns" / campaign_id
    campaign_dir.mkdir(parents=True, exist_ok=True)

    suffix = Path(file.filename or "upload.jpg").suffix or ".jpg"
    dest = campaign_dir / f"source{suffix}"
    with dest.open("wb") as f:
        shutil.copyfileobj(file.file, f)

    campaign.source_image_filename = dest.name
    campaign.source_image_path = str(dest.relative_to(settings.media_dir))
    db.commit()

    return {"filename": dest.name, "path": str(dest), "size": dest.stat().st_size}


# ── Task asset download ──

@router.get("/{task_id}/assets")
def list_assets(task_id: str, db: Session = Depends(get_db)):
    assets = db.query(TaskAsset).filter(TaskAsset.task_id == task_id).all()
    return [a.to_dict() for a in assets]


@router.get("/{task_id}/assets/{asset_id}")
def download_asset(task_id: str, asset_id: int, db: Session = Depends(get_db)):
    asset = (
        db.query(TaskAsset)
        .filter(TaskAsset.task_id == task_id, TaskAsset.id == asset_id)
        .first()
    )
    if not asset:
        raise HTTPException(404, "Asset not found")
    if not asset.file_path or not Path(asset.file_path).exists():
        if asset.remote_url:
            return {"remote_url": asset.remote_url}
        raise HTTPException(404, "File not found on disk")
    return FileResponse(asset.file_path)
