# backend/engine/engine.py

# ------------------------------------------------------------
# SAFETY ENGINE PIPELINE
# Full end-to-end safety evaluation for each frame.
# Live cameras run in engine/camera_worker.py (one worker per camera);
# this module keeps uploaded-video analysis and re-exports the live
# functions the API uses.
# ------------------------------------------------------------

import cv2
import tempfile
import os
import logging
from typing import List, Dict, Any

from realtime.pipeline import Pipeline

from .objects import extract_objects_from_yolo
from .objects import match_objects
from .frame_state import build_frame_state
from .alerts import evaluate_all_alerts

# Live cameras (see camera_worker.py)
from .camera_worker import (  # noqa: F401
    apply_live_settings, camera_info, get_notifier, get_reviewer, get_worker,
    live_device_label, reload_camera, reload_notifier, start_cameras, stop_all,
)

logger = logging.getLogger(__name__)


def run_safety_engine(detections, model, static_zones=None, id_map=None, frame_id=0):
    objects = extract_objects_from_yolo(detections, model, id_map)
    relations = match_objects(objects)
    frame_state = build_frame_state(objects, relations, frame_id)
    alerts = evaluate_all_alerts(frame_state, static_zones)
    return alerts


def process_video_file(file_stream) -> Dict[str, Any]:
    with tempfile.NamedTemporaryFile(delete=False, suffix=".mp4") as tmp:
        tmp.write(file_stream.read())
        tmp_path = tmp.name

    cap = cv2.VideoCapture(tmp_path)
    if not cap.isOpened():
        os.remove(tmp_path)
        raise ValueError("Could not open uploaded video file.")

    yolo = Pipeline()
    alerts: List[Dict[str, Any]] = []
    frame_index = 0

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        detections = yolo.run(frame)
        frame_alerts = run_safety_engine(
            detections, yolo.model, id_map=yolo.id_map, frame_id=frame_index
        )

        # Alerts are dicts (getattr always returned None here before)
        for alert in frame_alerts:
            alerts.append({
                "frame": frame_index,
                "type": alert.get("type"),
                "severity": alert.get("severity"),
                "timestamp": cap.get(cv2.CAP_PROP_POS_MSEC) / 1000.0
            })

        frame_index += 1

    cap.release()
    os.remove(tmp_path)

    return {
        "total_frames": frame_index,
        "total_alerts": len(alerts),
        "alerts": alerts,
    }


def analyze_video(file_stream) -> Dict[str, Any]:
    result = process_video_file(file_stream)
    alerts = result.get("alerts", [])

    total_alerts = len(alerts)
    ppe_violations = sum(
        1 for a in alerts
        if (a.get("type") or "").lower().startswith("ppe")
    )

    risk_score = 0.0
    if result.get("total_frames", 0) > 0:
        risk_score = min(1.0, total_alerts / max(1, result["total_frames"]))

    return {
        "status": "completed",
        "risk_score": risk_score,
        "ppe_violations": ppe_violations,
        "total_frames": result.get("total_frames", 0),
        "total_alerts": total_alerts,
        "alerts": alerts,
    }
