# ------------------------------------------------------------
# REALTIME SERVICE
# Handles WebSocket connections and full AI live stream.
# ------------------------------------------------------------

from typing import List
from fastapi import WebSocket
import time
import base64
import cv2

from realtime.camera import Camera
from realtime.pipeline import Pipeline
from engine.engine import run_safety_engine
from engine.objects import extract_objects_from_yolo, match_objects
from engine.frame_state import build_frame_state


class RealtimeService:
    def __init__(self):
        self.active_connections: List[WebSocket] = []
        self.camera = Camera(0)
        self.pipeline = Pipeline()
        self.frame_id = 0
        self.last_time = time.time()

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)

    async def send_frame(self, websocket: WebSocket):
        frame = self.camera.read()
        if frame is None:
            return

        # FPS calculation
        now = time.time()
        fps = 1.0 / (now - self.last_time)
        self.last_time = now

        # YOLO inference
        yolo_results = self.pipeline.model(frame)

        # Extract objects
        objects = extract_objects_from_yolo(yolo_results, self.pipeline.model)
        relations = match_objects(objects)
        frame_state = build_frame_state(objects, relations)

        # Safety engine alerts
        alerts = run_safety_engine(yolo_results, self.pipeline.model, id_map=self.pipeline.id_map)

        # Convert persons[] for frontend
        persons = []
        for obj in objects:
            if obj["class"] == "person":
                x1, y1, x2, y2 = obj["bbox"].tolist()
                persons.append({
                    "id": obj["id"],
                    "x": x1,
                    "y": y1,
                    "w": x2 - x1,
                    "h": y2 - y1,
                    "ppe": True,   # engine alerts will override this
                    "label": f"Person #{obj['id']}"
                })

        # Apply PPE alerts to persons[]
        for alert in alerts:
            if alert["type"] == "ppe_missing" and alert["person_id"] is not None:
                for p in persons:
                    if p["id"] == alert["person_id"]:
                        p["ppe"] = False
                        p["label"] += " ⚠"

        # Encode frame to base64
        _, buffer = cv2.imencode(".jpg", frame)
        frame_b64 = base64.b64encode(buffer).decode("utf-8")

        # Increase frame counter
        self.frame_id += 1

        # Send full payload
        await websocket.send_json({
            "frame": frame_b64,
            "frame_id": self.frame_id,
            "fps": round(fps, 1),
            "persons": persons,
            "alerts": alerts
        })
