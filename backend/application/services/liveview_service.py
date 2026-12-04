# backend/application/services/liveview_service.py

# ------------------------------------------------------------
# LIVEVIEW SERVICE
# Streams one camera's picture to a browser, plus the alarms of ALL
# cameras. The cameras themselves run in the background
# (engine/camera_worker.py); this only reads their latest result, so
# a browser never slows down or drives the detection.
# ------------------------------------------------------------

import asyncio

from fastapi import WebSocket

from engine.camera_worker import (camera_info, cursor_for_recent_alerts, events_since,
                                  get_worker)

SEND_INTERVAL = 0.03      # check for a new picture / events this often
STATUS_INTERVAL = 1.0     # without a picture, send the camera status this often


class LiveViewService:
    async def connect(self, websocket: WebSocket):
        await websocket.accept()

    async def stream(self, websocket: WebSocket, camera_id: int):
        """Runs until the browser disconnects (send_json then raises)."""
        cursor = cursor_for_recent_alerts()   # replay the latest alarms once
        last_picture = None
        last_status = 0.0
        loop = asyncio.get_running_loop()
        while True:
            events, cursor = events_since(cursor)
            worker = get_worker(camera_id)
            picture = worker.latest if worker else None
            now = loop.time()

            new_picture = picture is not None and picture is not last_picture
            if new_picture or events or now - last_status >= STATUS_INTERVAL:
                payload = dict(picture) if new_picture else {}
                payload["camera_id"] = camera_id
                payload["camera"] = camera_info(camera_id)
                payload["alerts"] = [e["data"] for e in events if e["kind"] == "alert"]
                payload["ai_reviews"] = [e["data"] for e in events if e["kind"] == "ai_review"]
                payload["notifications"] = [e["data"] for e in events
                                            if e["kind"] == "notification"]
                await websocket.send_json(payload)
                last_picture = picture if new_picture else last_picture
                last_status = now

            await asyncio.sleep(SEND_INTERVAL)
