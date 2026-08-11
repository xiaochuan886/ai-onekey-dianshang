"""FastAPI dependencies: auth and database session."""

import uuid
from fastapi import Header, HTTPException, Depends
from ..config import settings
from ..db import get_db
from sqlalchemy.orm import Session


def verify_api_key(x_api_key: str = Header(default="")):
    """Verify API key for CLI/agent access. Web UI is exempt (uses cookies)."""
    if x_api_key and x_api_key in settings.valid_api_keys:
        return x_api_key
    raise HTTPException(status_code=401, detail="Invalid or missing API key")


def get_task_id() -> str:
    return uuid.uuid4().hex[:12]


db_session = Depends(get_db)
api_key_dep = Depends(verify_api_key)
