# backend/api/realtime_api.py

# ------------------------------------------------------------
# REALTIME ENDPOINTS (WEBSOCKET)
# Provides live camera feed, AI status and real-time events.
# ------------------------------------------------------------

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends
from application.services.realtime_service import RealtimeService
from core.security import get_current_user

router = APIRouter(prefix="/realtime", tags=["Realtime"])


# WebSocket endpoint for live stream
@router.websocket("/ws")
async def realtime_ws(websocket: WebSocket):
    service = RealtimeService()
    await service.connect(websocket)

    try:
        while True:
            await service.send_frame(websocket)
    except WebSocketDisconnect:
        service.disconnect(websocket)
