"""Pydantic schemas for API request/response."""

from pydantic import BaseModel
from typing import Optional


# ── Campaign ──

class CampaignCreate(BaseModel):
    name: str = ""
    selling_points: str = ""
    category: str = ""
    audience: str = ""
    tone: str = ""
    platforms: str = "xiaohongshu,douyin,taobao"


class CampaignUpdate(BaseModel):
    name: Optional[str] = None
    selling_points: Optional[str] = None
    category: Optional[str] = None
    audience: Optional[str] = None
    tone: Optional[str] = None
    platforms: Optional[str] = None
    status: Optional[str] = None


class CampaignResponse(BaseModel):
    id: str
    status: str = "draft"
    name: str = ""
    selling_points: str = ""
    category: str = ""
    audience: str = ""
    tone: str = ""
    platforms: str = ""
    source_image_filename: str = ""
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    tasks: list = []  # list of TaskResponse, populated by API layer


# ── Task ──

class TaskCreate(BaseModel):
    campaign_id: str
    task_type: str = "video"  # video / whitebg / detail_page / xhs_image / poster
    ratio: str = "9:16"
    segment_duration: int = 15
    priority: int = 0


class TaskUpdate(BaseModel):
    status: Optional[str] = None
    priority: Optional[int] = None
    ratio: Optional[str] = None


class TaskResponse(BaseModel):
    id: str
    campaign_id: str = ""
    task_type: str = "video"
    status: str = "queued"
    priority: int = 0
    ratio: str = "9:16"
    segment_duration: int = 15
    analysis: dict = {}
    brief: dict = {}
    storyboard: dict = {}
    platform_copy: dict = {}
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    started_at: Optional[str] = None
    completed_at: Optional[str] = None
    error: str = ""
    current_stage_detail: str = ""
    progress_pct: int = 0
    publish_status: str = "pending"
    assets: list = []


class AssetResponse(BaseModel):
    id: int
    task_id: str
    asset_type: str
    label: str
    file_path: str
    remote_url: str
    created_at: Optional[str] = None


# ── Batch create ──

class BatchTaskCreate(BaseModel):
    """Create multiple task types under one campaign."""
    campaign_id: str
    task_types: list[str]  # e.g. ["video", "whitebg", "detail_page"]


# ── Queue stats ──

class QueueStats(BaseModel):
    queued: int = 0
    processing: int = 0
    ready: int = 0
    failed: int = 0
    total: int = 0
    worker_concurrency: int = 2


# ── Platform accounts (Batch 2) ──

class PlatformAccountCreate(BaseModel):
    platform: str  # douyin, xiaohongshu, tencent, taobao
    account_name: str = ""


class PlatformAccountResponse(BaseModel):
    id: int
    platform: str = ""
    account_name: str = ""
    auth_state_path: str = ""
    is_active: bool = True
    logged_in: bool = False
    last_used_at: Optional[str] = None
    created_at: Optional[str] = None


# ── Publishing (Batch 2) ──

class PublishRequest(BaseModel):
    platform: str  # douyin, xiaohongshu, tencent, taobao
    account_id: int


class PublishRecordResponse(BaseModel):
    id: int
    task_id: str = ""
    platform: str = ""
    account_id: Optional[int] = None
    status: str = "pending"
    published_url: str = ""
    published_at: Optional[str] = None
    message: str = ""
    created_at: Optional[str] = None
