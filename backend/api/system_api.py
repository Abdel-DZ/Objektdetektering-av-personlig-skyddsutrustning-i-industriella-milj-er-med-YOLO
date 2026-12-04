# backend/api/system_api.py

# ------------------------------------------------------------
# SYSTEM (admin only)
#   GET  /system/backups   copies of the database + when the last one was made
#   POST /system/backups   make a copy now
#   GET  /system/privacy   how long the detailed per-person log is kept
#   POST /system/privacy   change it {"retention_days": 90} / {"run_now": true}
# ------------------------------------------------------------

import asyncio
import json
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from core.security import require_role
from engine import backup

router = APIRouter(prefix="/system", tags=["System"])
_admin = require_role("admin")


def _view():
    return {
        "supported": backup.db_file() is not None,
        "folder": backup.backup_dir(),
        "keep": backup.keep_count(),
        "last_error": backup.last_error,
        "backups": backup.list_backups(),
    }


@router.get("/backups")
async def get_backups(current_user=Depends(_admin)):
    return _view()


@router.post("/backups")
async def make_backup(current_user=Depends(_admin)):
    try:
        await asyncio.to_thread(backup.backup_now)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Säkerhetskopieringen misslyckades: {e}")
    return _view()


# ------------------------------------------------------------
# DATA RETENTION (engine/retention.py)
# ------------------------------------------------------------
class PrivacyRequest(BaseModel):
    retention_days: Optional[int] = Field(None, ge=7, le=3650)
    run_now: bool = False


def _privacy_view():
    from engine import retention
    from infrastructure.persistence.db import SessionLocal
    from domain.entities.person_compliance import PersonCompliance
    from domain.entities.daily_summary import DailySummary
    from sqlalchemy import func
    db = SessionLocal()
    try:
        oldest_detail = db.query(func.min(PersonCompliance.day)).scalar()
        oldest_summary = db.query(func.min(DailySummary.date)).scalar()
    finally:
        db.close()
    return {
        "retention_days": retention.retention_days(),
        "backup_keep_days": backup.keep_count(),
        "oldest_detail_day": oldest_detail,
        "oldest_summary_day": oldest_summary,
        "last_run": retention.last_run,
        "last_error": retention.last_error,
    }


@router.get("/privacy")
async def get_privacy(current_user=Depends(_admin)):
    return await asyncio.to_thread(_privacy_view)


def _apply_privacy(request: PrivacyRequest):
    from engine import retention
    from engine.settings import SETTINGS_PATH
    from infrastructure.persistence.db import SessionLocal
    if request.retention_days is not None:
        with open(SETTINGS_PATH, encoding="utf-8") as f:
            settings = json.load(f)
        settings.setdefault("PRIVACY", {})["retention_days"] = request.retention_days
        with open(SETTINGS_PATH, "w", encoding="utf-8") as f:
            json.dump(settings, f, indent=4, ensure_ascii=False)
    if request.run_now:
        db = SessionLocal()
        try:
            retention.summarize_and_delete(db)
        finally:
            db.close()
    return _privacy_view()


@router.post("/privacy")
async def set_privacy(request: PrivacyRequest, current_user=Depends(_admin)):
    try:
        return await asyncio.to_thread(_apply_privacy, request)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Kunde inte spara: {e}")
