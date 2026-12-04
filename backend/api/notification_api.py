# backend/api/notification_api.py

# ------------------------------------------------------------
# NOTIFICATION SETTINGS (admin / manager only)
#   GET  /notifications/settings
#   POST /notifications/settings   partial update
#   POST /notifications/test       sends a test message now
# The SMTP server itself is configured in backend/.env.
# ------------------------------------------------------------

import asyncio
from datetime import datetime
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, EmailStr, Field, field_validator

from core.security import require_role
from infrastructure.persistence.db import SessionLocal
from infrastructure.repositories.notification_settings_repository_impl import (
    NotificationSettingsRepository)

router = APIRouter(prefix="/notifications", tags=["Notifications"])
_editors = require_role("admin", "manager")


class NotificationSettingsRequest(BaseModel):
    enabled: Optional[bool] = None
    only_confirmed: Optional[bool] = None
    email_enabled: Optional[bool] = None
    email_to: Optional[List[EmailStr]] = Field(None, max_length=20)
    teams_enabled: Optional[bool] = None
    teams_webhook_url: Optional[str] = Field(None, max_length=2000)
    max_per_hour: Optional[int] = Field(None, ge=1, le=1000)

    @field_validator("teams_webhook_url")
    @classmethod
    def _https_only(cls, v):
        local = v and v.startswith(("http://127.0.0.1", "http://localhost"))  # local testing
        if v and not v.startswith("https://") and not local:
            raise ValueError("Teams-webhooken måste börja med https://")
        return v


def _view(cfg):
    from engine.engine import get_notifier
    from engine.notify import smtp_configured
    n = get_notifier()
    return {
        **cfg,
        "smtp_configured": smtp_configured(),
        "channels_active": n.channels(),
        "sent_last_hour": n.limit.used(),
        "last_error": n.last_error,
    }


def _load():
    db = SessionLocal()
    try:
        return NotificationSettingsRepository(db).get()
    finally:
        db.close()


@router.get("/settings")
async def get_settings(current_user=Depends(_editors)):
    return _view(_load())


@router.post("/settings")
async def update_settings(request: NotificationSettingsRequest, current_user=Depends(_editors)):
    from engine.engine import reload_notifier
    db = SessionLocal()
    try:
        cfg = NotificationSettingsRepository(db).update(request.model_dump(exclude_none=True))
    finally:
        db.close()
    reload_notifier()
    return _view(cfg)


@router.post("/test")
async def send_test(current_user=Depends(_editors)):
    from engine.engine import get_notifier
    n = get_notifier()
    if not n.channels():
        raise HTTPException(status_code=400, detail="Ingen kanal är aktiv och konfigurerad.")
    alarm = {"test": True, "person_id": 0, "missing": [], "started_at": datetime.now()}
    result = await asyncio.to_thread(n.send_now, alarm)
    return {"result": result}
