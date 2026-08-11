"""ORM models for campaigns, tasks, assets, publishing and metrics."""

import json
from datetime import datetime, timezone
from sqlalchemy import Column, String, Text, Integer, DateTime, Boolean, ForeignKey
from .db import Base


def utcnow():
    return datetime.now(timezone.utc)


# ── Task types and status machine ──

# Each campaign can spawn tasks of these types:
TASK_TYPES = ["video", "whitebg", "detail_page", "xhs_image", "poster"]

# Unified processing stages (fixes the old 3-way inconsistency):
# draft → queued → processing → <stage-specific status> → ready/failed
PROCESSING_STAGES = [
    "image_optimizing",
    "scripting",
    "storyboard_generating",
    "video_generating",
    "image_generating",
    "copy_writing",
]
FINAL_STATUS = "ready"
FAILED_STATUS = "failed"

# Publish status for Batch 2 (platform publishing)
PUBLISH_STATUSES = ["pending", "publishing", "published", "failed"]


# ── Campaign: product-level entity ──

class Campaign(Base):
    __tablename__ = "campaigns"

    id = Column(String, primary_key=True)
    status = Column(String, default="draft")  # draft / active

    # Product info
    name = Column(String, default="")
    selling_points = Column(Text, default="")
    category = Column(String, default="")
    audience = Column(String, default="")
    tone = Column(String, default="")
    platforms = Column(String, default="xiaohongshu,douyin,taobao")

    # Source material
    source_image_path = Column(String, default="")
    source_image_filename = Column(String, default="")

    # Timestamps
    created_at = Column(DateTime, default=utcnow)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "status": self.status,
            "name": self.name,
            "selling_points": self.selling_points,
            "category": self.category,
            "audience": self.audience,
            "tone": self.tone,
            "platforms": self.platforms,
            "source_image_filename": self.source_image_filename,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


# ── Task: a single deliverable (one material type) under a campaign ──

class Task(Base):
    __tablename__ = "tasks"

    id = Column(String, primary_key=True)
    campaign_id = Column(String, ForeignKey("campaigns.id"), index=True)
    task_type = Column(String, default="video", index=True)  # see TASK_TYPES
    status = Column(String, default="queued", index=True)
    priority = Column(Integer, default=0, index=True)

    # Type-specific config (e.g. ratio for video/poster, panel count for xhs)
    ratio = Column(String, default="9:16")
    segment_duration = Column(Integer, default=15)

    # Pipeline JSON results (shared across types, populated as needed)
    analysis = Column(Text, default="{}")
    brief = Column(Text, default="{}")
    storyboard = Column(Text, default="{}")
    platform_copy = Column(Text, default="{}")

    # Timestamps
    created_at = Column(DateTime, default=utcnow)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow)
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)

    # Error / progress
    error = Column(Text, default="")
    current_stage_detail = Column(String, default="")
    progress_pct = Column(Integer, default=0)

    # Worker claim
    worker_id = Column(String, default="")

    # Publish status (Batch 2)
    publish_status = Column(String, default="pending")

    def set_json(self, field: str, value: dict):
        setattr(self, field, json.dumps(value, ensure_ascii=False))

    def get_json(self, field: str) -> dict:
        raw = getattr(self, field) or "{}"
        try:
            return json.loads(raw)
        except (json.JSONDecodeError, TypeError):
            return {}

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "campaign_id": self.campaign_id,
            "task_type": self.task_type,
            "status": self.status,
            "priority": self.priority,
            "ratio": self.ratio,
            "segment_duration": self.segment_duration,
            "analysis": self.get_json("analysis"),
            "brief": self.get_json("brief"),
            "storyboard": self.get_json("storyboard"),
            "platform_copy": self.get_json("platform_copy"),
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "error": self.error,
            "current_stage_detail": self.current_stage_detail,
            "progress_pct": self.progress_pct,
            "publish_status": self.publish_status,
        }


# ── TaskAsset: generated files ──

class TaskAsset(Base):
    __tablename__ = "task_assets"

    id = Column(Integer, primary_key=True, autoincrement=True)
    task_id = Column(String, index=True)
    asset_type = Column(String)  # source_image, optimized_image, whitebg_image,
                                  # detail_page, xhs_image, poster, final_video, etc.
    label = Column(String, default="")
    file_path = Column(String, default="")
    remote_url = Column(String, default="")
    created_at = Column(DateTime, default=utcnow)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "task_id": self.task_id,
            "asset_type": self.asset_type,
            "label": self.label,
            "file_path": self.file_path,
            "remote_url": self.remote_url,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


# ── Batch 2: Platform accounts & publishing ──

class PlatformAccount(Base):
    """Multi-platform login session management (Batch 2)."""
    __tablename__ = "platform_accounts"

    id = Column(Integer, primary_key=True, autoincrement=True)
    platform = Column(String, index=True)  # taobao, xiaohongshu, tencent, douyin
    account_name = Column(String, default="")
    auth_state_path = Column(String, default="")  # storage_state JSON path
    is_active = Column(Boolean, default=True)
    last_used_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=utcnow)

    def to_dict(self) -> dict:
        from pathlib import Path
        # Check if auth file exists → login status
        logged_in = bool(self.auth_state_path and Path(self.auth_state_path).exists())
        return {
            "id": self.id,
            "platform": self.platform,
            "account_name": self.account_name,
            "auth_state_path": self.auth_state_path,
            "is_active": self.is_active,
            "logged_in": logged_in,
            "last_used_at": self.last_used_at.isoformat() if self.last_used_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class PublishRecord(Base):
    """Records each publish attempt (Batch 2)."""
    __tablename__ = "publish_records"

    id = Column(Integer, primary_key=True, autoincrement=True)
    task_id = Column(String, index=True)
    platform = Column(String, index=True)
    account_id = Column(Integer, nullable=True)
    status = Column(String, default="pending")  # pending/publishing/published/failed
    published_url = Column(String, default="")
    published_at = Column(DateTime, nullable=True)
    message = Column(Text, default="")
    created_at = Column(DateTime, default=utcnow)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "task_id": self.task_id,
            "platform": self.platform,
            "account_id": self.account_id,
            "status": self.status,
            "published_url": self.published_url,
            "published_at": self.published_at.isoformat() if self.published_at else None,
            "message": self.message,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


# ── Batch 3: Effect tracking ──

class MetricsSnapshot(Base):
    """Periodic metrics snapshot for published content (Batch 3)."""
    __tablename__ = "metrics_snapshots"

    id = Column(Integer, primary_key=True, autoincrement=True)
    publish_record_id = Column(Integer, ForeignKey("publish_records.id"), index=True)
    platform = Column(String, index=True)
    views = Column(Integer, default=0)
    likes = Column(Integer, default=0)
    comments = Column(Integer, default=0)
    shares = Column(Integer, default=0)
    extra = Column(Text, default="{}")  # platform-specific metrics as JSON
    fetched_at = Column(DateTime, default=utcnow)
