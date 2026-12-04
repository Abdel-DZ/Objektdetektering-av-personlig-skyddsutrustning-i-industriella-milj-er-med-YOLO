# backend/api/system_api.py

# ------------------------------------------------------------
# SYSTEM (admin only)
#   GET  /system/backups   copies of the database + when the last one was made
#   POST /system/backups   make a copy now
# ------------------------------------------------------------

import asyncio

from fastapi import APIRouter, Depends, HTTPException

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
