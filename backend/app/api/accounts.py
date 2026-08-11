"""Platform account management API endpoints."""

from datetime import datetime, timezone
from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import desc
from ..db import get_db
from ..config import settings
from ..models import PlatformAccount
from ..schemas import PlatformAccountCreate, PlatformAccountResponse

router = APIRouter(prefix="/api/accounts", tags=["accounts"])

SUPPORTED_PLATFORMS = ["douyin", "xiaohongshu", "tencent", "taobao"]

PLATFORM_LABELS = {
    "douyin": "抖音",
    "xiaohongshu": "小红书",
    "tencent": "微信视频号",
    "taobao": "淘宝",
}


def _auth_state_path(platform: str, account_id: int) -> str:
    """Generate the storage_state JSON path for an account."""
    auth_dir = Path(settings.data_dir) / "auth"
    auth_dir.mkdir(parents=True, exist_ok=True)
    return str(auth_dir / f"{platform}_{account_id}.json")


@router.get("", response_model=list[PlatformAccountResponse])
def list_accounts(
    platform: str | None = None,
    db: Session = Depends(get_db),
):
    q = db.query(PlatformAccount)
    if platform:
        q = q.filter(PlatformAccount.platform == platform)
    accounts = q.order_by(desc(PlatformAccount.created_at)).all()
    return [PlatformAccountResponse(**a.to_dict()) for a in accounts]


@router.post("", response_model=PlatformAccountResponse, status_code=201)
def create_account(body: PlatformAccountCreate, db: Session = Depends(get_db)):
    if body.platform not in SUPPORTED_PLATFORMS:
        raise HTTPException(400, f"Unsupported platform. Must be one of: {SUPPORTED_PLATFORMS}")

    account = PlatformAccount(
        platform=body.platform,
        account_name=body.account_name or PLATFORM_LABELS.get(body.platform, body.platform),
    )
    db.add(account)
    db.commit()
    db.refresh(account)

    # Set auth_state_path now that we have the ID
    account.auth_state_path = _auth_state_path(body.platform, account.id)
    db.commit()
    db.refresh(account)
    return PlatformAccountResponse(**account.to_dict())


@router.delete("/{account_id}", status_code=204)
def delete_account(account_id: int, db: Session = Depends(get_db)):
    account = db.query(PlatformAccount).filter(PlatformAccount.id == account_id).first()
    if not account:
        raise HTTPException(404, "Account not found")
    # Optionally delete the auth file
    if account.auth_state_path and Path(account.auth_state_path).exists():
        Path(account.auth_state_path).unlink()
    db.delete(account)
    db.commit()


@router.get("/platforms")
def list_supported_platforms():
    """Return supported platforms with labels."""
    return [{"id": p, "label": PLATFORM_LABELS.get(p, p)} for p in SUPPORTED_PLATFORMS]


@router.post("/{account_id}/login")
def trigger_login(account_id: int, db: Session = Depends(get_db)):
    """Trigger QR-code login for an account. Opens a browser for scanning.

    This is a blocking endpoint — it returns after login completes or times out.
    The frontend should call this in a way that doesn't block the UI (e.g. new tab or background).
    """
    account = db.query(PlatformAccount).filter(PlatformAccount.id == account_id).first()
    if not account:
        raise HTTPException(404, "Account not found")

    platform = account.platform
    auth_path = account.auth_state_path or _auth_state_path(platform, account_id)

    # Close DB session during the long-running login (user scans QR code)
    # to avoid stale session issues, then re-query after.
    db.close()

    from ..services.publisher import setup_login
    result = setup_login(platform, auth_path)

    # Reopen fresh session to update account status
    from ..db import SessionLocal
    db2 = SessionLocal()
    try:
        account = db2.query(PlatformAccount).filter(PlatformAccount.id == account_id).first()
        if result.get("status") == "success":
            account.auth_state_path = auth_path
            account.last_used_at = datetime.now(timezone.utc)
            account.is_active = True
            db2.commit()
            return {"status": "success", "message": f"{PLATFORM_LABELS.get(platform)} 登录成功"}
        else:
            return {"status": "failed", "message": result.get("message", "Login failed")}
    finally:
        db2.close()
