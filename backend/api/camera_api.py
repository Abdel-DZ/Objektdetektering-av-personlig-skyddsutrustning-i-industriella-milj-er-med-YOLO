# backend/api/camera_api.py

# ------------------------------------------------------------
# CAMERAS
#   GET    /cameras          everyone logged in (source only for editors:
#                            an RTSP address can contain a password)
#   POST   /cameras          admin / manager
#   PUT    /cameras/{id}     admin / manager
#   DELETE /cameras/{id}     admin / manager
#   GET    /cameras/overview latest picture + counts of every camera
# A change starts / restarts / stops that camera's background worker.
# ------------------------------------------------------------

import asyncio
from typing import Literal, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, field_validator

from core.security import get_current_user, require_role
from infrastructure.persistence.db import SessionLocal
from infrastructure.repositories.camera_repository_impl import CameraRepository

router = APIRouter(prefix="/cameras", tags=["Cameras"])
_editors = require_role("admin", "manager")
MAX_CAMERAS = 16


class CameraRequest(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=60)
    source: Optional[str] = Field(None, min_length=1, max_length=1000)
    enabled: Optional[bool] = None
    # ppe_profile "global" / sahi "default" = follow the global setting
    ppe_profile: Optional[str] = Field(None, max_length=60)
    sahi: Optional[Literal["default", "on", "off"]] = None

    @field_validator("name", "source")
    @classmethod
    def _strip(cls, v):
        if v is None:
            return v
        v = v.strip()
        if not v:
            raise ValueError("får inte vara tomt")
        return v


def _can_edit(user) -> bool:
    return (user.role or "").lower() in ("admin", "manager")


def _view(row, user):
    from engine.camera_worker import camera_info
    out = {"id": row.id, "name": row.name, "enabled": bool(row.enabled),
           "ppe_profile": row.ppe_profile or "global",
           "sahi": row.sahi or "default",
           **camera_info(row.id)}
    if _can_edit(user):
        out["source"] = row.source
    return out


@router.get("")
async def list_cameras(current_user=Depends(get_current_user)):
    db = SessionLocal()
    try:
        return {"cameras": [_view(c, current_user) for c in CameraRepository(db).list()],
                "can_edit": _can_edit(current_user)}
    finally:
        db.close()


@router.get("/overview")
async def overview(current_user=Depends(get_current_user)):
    from engine.camera_worker import get_worker
    db = SessionLocal()
    try:
        rows = [(c.id, c.name, bool(c.enabled)) for c in CameraRepository(db).list()]
    finally:
        db.close()
    out = []
    for cam_id, name, enabled in rows:
        worker = get_worker(cam_id)
        base = worker.overview() if worker else {
            "status": "stopped", "error": None, "fps": None, "device": None,
            "frame": None, "persons": 0, "violations": 0}
        out.append({"id": cam_id, "name": name, "enabled": enabled, **base})
    return {"cameras": out}


def _changes(request: CameraRequest) -> dict:
    from engine.settings import profile_keys
    changes = request.model_dump(exclude_none=True)
    if "ppe_profile" in changes:
        if changes["ppe_profile"] == "global":
            changes["ppe_profile"] = None
        elif changes["ppe_profile"] not in profile_keys():
            raise HTTPException(status_code=422, detail="Okänd PPE-profil.")
    if changes.get("sahi") == "default":
        changes["sahi"] = None
    return changes


async def _reload(cam_id):
    from engine.camera_worker import reload_camera
    import os
    if os.environ.get("PPE_START_CAMERAS", "1") != "0":
        await asyncio.to_thread(reload_camera, cam_id)


@router.post("")
async def add_camera(request: CameraRequest, current_user=Depends(_editors)):
    if not request.name or not request.source:
        raise HTTPException(status_code=422, detail="Namn och källa krävs.")
    db = SessionLocal()
    try:
        repo = CameraRepository(db)
        if len(repo.list()) >= MAX_CAMERAS:
            raise HTTPException(status_code=400, detail=f"Högst {MAX_CAMERAS} kameror.")
        changes = _changes(request)
        row = repo.create(request.name, request.source,
                          True if request.enabled is None else request.enabled)
        cam_id = row.id
        repo.update(cam_id, {k: changes[k] for k in ("ppe_profile", "sahi") if k in changes})
    finally:
        db.close()
    await _reload(cam_id)
    return await _get(cam_id, current_user)


@router.put("/{cam_id}")
async def update_camera(cam_id: int, request: CameraRequest, current_user=Depends(_editors)):
    db = SessionLocal()
    try:
        if CameraRepository(db).update(cam_id, _changes(request)) is None:
            raise HTTPException(status_code=404, detail="Kameran finns inte.")
    finally:
        db.close()
    await _reload(cam_id)
    return await _get(cam_id, current_user)


@router.delete("/{cam_id}")
async def delete_camera(cam_id: int, current_user=Depends(_editors)):
    db = SessionLocal()
    try:
        if not CameraRepository(db).delete(cam_id):
            raise HTTPException(status_code=404, detail="Kameran finns inte.")
    finally:
        db.close()
    await _reload(cam_id)   # stops its worker; its logs stay in the database
    return {"deleted": cam_id}


async def _get(cam_id, user):
    db = SessionLocal()
    try:
        row = CameraRepository(db).get(cam_id)
        return _view(row, user)
    finally:
        db.close()
