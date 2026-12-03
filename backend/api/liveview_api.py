# backend/api/liveview_api.py

# ------------------------------------------------------------
# LIVEVIEW ENDPOINTS (WEBSOCKET + REST)
# Provides real-time camera feed and PPE profile management.
# ------------------------------------------------------------

import asyncio
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from application.services.liveview_service import LiveViewService
from core.security import get_user_from_token, require_role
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

    service = LiveViewService()
    await service.connect(websocket)

    try:
        while True:
            try:
                # Stream one frame (service handles None safely)
                await service.stream_frames(websocket)

            except Exception as e:
                # IMPORTANT: Do NOT close WebSocket on frame errors
                print(f"Error streaming frames: {e}")

            # Prevent CPU overload
            await asyncio.sleep(0.001)

    except WebSocketDisconnect:
        service.disconnect(websocket)

    except Exception as e:
        print("STREAM ERROR:", e)
        service.disconnect(websocket)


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