# backend/api/liveview_api.py

# ------------------------------------------------------------
# LIVEVIEW ENDPOINTS (WEBSOCKET + REST)
# Provides real-time camera feed and PPE profile management.
# ------------------------------------------------------------

import asyncio
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends, status
from fastapi.responses import JSONResponse
from typing import Literal, Optional
from pydantic import BaseModel, Field
from application.services.liveview_service import LiveViewService
from core.security import get_user_from_token, require_role, get_current_user
from infrastructure.persistence.db import SessionLocal
import json
import os

# The frontend connects to: ws://localhost:8000/realtime/ws
# So the prefix MUST be /realtime, not /liveview
router = APIRouter(prefix="/realtime", tags=["LiveView"])


# ------------------------------------------------------------
# PPE PROFILE SWITCH REQUEST SCHEMA
# ------------------------------------------------------------
class PPEProfileRequest(BaseModel):
    profile: str


# ------------------------------------------------------------
# DETECTION SETTINGS REQUEST SCHEMA (all fields optional)
# ------------------------------------------------------------
class DetectionSettingsRequest(BaseModel):
    sahi_enabled: Optional[bool] = None
    reid_enabled: Optional[bool] = None
    reid_match_threshold: Optional[float] = Field(None, ge=0.5, le=0.99)
    ai_enabled: Optional[bool] = None
    ai_max_per_hour: Optional[int] = Field(None, ge=1, le=5000)
    device: Optional[Literal["auto", "gpu", "cpu"]] = None
    max_fps: Optional[int] = Field(None, ge=0, le=60)   # 0 = no limit


@router.websocket("/ws")
async def liveview_ws(websocket: WebSocket):
    """
    WebSocket endpoint for real-time camera streaming.
    Accepts connection, streams frames continuously,
    and handles clean disconnect.

    Browsers cannot set headers on a WebSocket, so the JWT is sent as
    a query parameter: ws://host/realtime/ws?token=<jwt>
    """

    token = websocket.query_params.get("token", "")
    db = SessionLocal()
    try:
        user = get_user_from_token(token, db)
    finally:
        db.close()

    if not user:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    # Which camera's picture to show: ?camera_id=2 (default: the first one)
    try:
        camera_id = int(websocket.query_params.get("camera_id", "0"))
    except ValueError:
        camera_id = 0
    if camera_id <= 0:
        from infrastructure.repositories.camera_repository_impl import CameraRepository
        db = SessionLocal()
        try:
            cams = CameraRepository(db).list()
            camera_id = cams[0].id if cams else 0
        finally:
            db.close()

    service = LiveViewService()
    await service.connect(websocket)
    try:
        await service.stream(websocket, camera_id)
    except WebSocketDisconnect:
        pass
    except Exception as e:
        # A closed connection ends up here too (send on a closed socket)
        print("STREAM ERROR:", e)


# ------------------------------------------------------------
# PPE PROFILE SWITCH ENDPOINT
# Updates active PPE profile in settings.json
# ------------------------------------------------------------
@router.post("/ppe-profile")
async def switch_ppe_profile(
    request: PPEProfileRequest,
    current_user=Depends(require_role("admin", "manager")),
):
    try:
        settings_path = os.path.join(
            os.path.dirname(__file__), "..", "settings.json"
        )

        with open(settings_path) as f:
            settings = json.load(f)

        profiles = settings.get("PPE_PROFILES", {}).get("profiles", {})

        # Validate requested profile exists
        if request.profile not in profiles:
            return JSONResponse(
                status_code=400,
                content={"error": f"Profile '{request.profile}' does not exist."}
            )

        # Update active profile
        settings["PPE_PROFILES"]["active_profile"] = request.profile

        with open(settings_path, "w") as f:
            json.dump(settings, f, indent=4)

        return {"status": "ok", "active_profile": request.profile}

    except FileNotFoundError:
        return JSONResponse(
            status_code=500,
            content={"error": "settings.json not found."}
        )

    except Exception as e:
        return JSONResponse(
            status_code=500,
            content={"error": f"Unexpected error: {str(e)}"}
        )


# ------------------------------------------------------------
# DETECTION SETTINGS — SAHI and same-day re-identification
# Everyone logged in can read them; admin/manager can change them.
# Changes are saved in settings.json and applied to the running camera
# without a restart (today's re-identification memory is kept).
# ------------------------------------------------------------
def _settings_path():
    return os.path.join(os.path.dirname(__file__), "..", "settings.json")


def _detection_view(det, user):
    from realtime.device import normalize, gpu_available
    from engine.engine import live_device_label
    from engine.settings import get_ai_review_settings
    from engine.ai_review import AlarmReviewer
    from engine.engine import get_reviewer
    ai = get_ai_review_settings()
    reviewer = get_reviewer()
    return {
        "ai_enabled": bool(ai["enabled"]),
        "ai_model": ai["model"],
        "ai_max_per_hour": int(ai["max_per_hour"]),
        "ai_used_last_hour": reviewer.limit.used(),
        "ai_key_present": AlarmReviewer.key_present(),
        "ai_last_error": reviewer.last_error,
        "sahi_enabled": bool(det["sahi"].get("enabled")),
        "reid_enabled": bool(det["reid"].get("enabled")),
        "reid_match_threshold": float(det["reid"].get("match_threshold", 0.95)),
        "device": normalize(det.get("device")),
        "max_fps": int(det.get("max_fps") or 0),
        "device_active": live_device_label(),
        "gpu_available": gpu_available(),
        "can_edit": (user.role or "").lower() in ("admin", "manager"),
    }


@router.get("/detection-settings")
async def get_detection_settings_api(current_user=Depends(get_current_user)):
    from engine.settings import get_detection_settings
    return _detection_view(get_detection_settings(), current_user)


@router.post("/detection-settings")
async def update_detection_settings(
    request: DetectionSettingsRequest,
    current_user=Depends(require_role("admin", "manager")),
):
    try:
        with open(_settings_path(), encoding="utf-8") as f:
            settings = json.load(f)

        det = settings.setdefault("DETECTION", {})
        sahi = det.setdefault("sahi", {})
        reid = det.setdefault("reid", {})
        if request.sahi_enabled is not None:
            sahi["enabled"] = request.sahi_enabled
        if request.reid_enabled is not None:
            reid["enabled"] = request.reid_enabled
        if request.reid_match_threshold is not None:
            reid["match_threshold"] = round(request.reid_match_threshold, 2)
        if request.device is not None:
            det["device"] = request.device
        if request.max_fps is not None:
            det["max_fps"] = request.max_fps
        ai = settings.setdefault("AI_REVIEW", {})
        if request.ai_enabled is not None:
            ai["enabled"] = request.ai_enabled
        if request.ai_max_per_hour is not None:
            ai["max_per_hour"] = request.ai_max_per_hour

        with open(_settings_path(), "w", encoding="utf-8") as f:
            json.dump(settings, f, indent=4, ensure_ascii=False)

        from engine.settings import get_detection_settings
        from engine.engine import apply_live_settings
        await asyncio.to_thread(apply_live_settings)
        return _detection_view(get_detection_settings(), current_user)

    except Exception as e:
        return JSONResponse(status_code=500, content={"error": f"Unexpected error: {str(e)}"})
