# backend/application/services/liveview_service.py

# ------------------------------------------------------------
# LIVEVIEW SERVICE
# Handles WebSocket connections and real-time frame streaming.
# ------------------------------------------------------------

import asyncio
from typing import List
from fastapi import WebSocket
from engine.engine import get_live_frame


class LiveViewService:
    def __init__(self):
        # List of active WebSocket connections
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        # Accept WebSocket connection and register it
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        # Remove WebSocket connection if it exists
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)

    async def stream_frames(self, websocket: WebSocket):
        """
        Continuously streams frames to the client while the WebSocket is active.
        Handles None payloads safely to avoid connection drops.
        """
        try:
            while websocket in self.active_connections:
                # YOLO is CPU/GPU-bound; run it in a thread so the server
                # keeps handling other requests while a frame is processed
                payload = await asyncio.to_thread(get_live_frame)

                # Skip empty frames (camera not ready, YOLO warmup, etc.)
                if payload is None:
                    await asyncio.sleep(0.03)
                    continue

                # Send frame payload to frontend
                await websocket.send_json(payload)

                # Small delay to control stream rate
                await asyncio.sleep(0.03)

        except Exception as e:
            # Log streaming errors (usually harmless on startup)
            print(f"Error streaming frames: {e}")

        finally:
            # Ensure connection is removed on exit
            self.disconnect(websocket)

    async def send_frame(self, websocket: WebSocket):
        """
        Sends a single frame to the client.
        Legacy method kept for compatibility.
        """
        try:
            payload = await asyncio.to_thread(get_live_frame)

            if payload is None:
                return

            await websocket.send_json(payload)

        except Exception:
            # Ignore single-frame errors
            pass
