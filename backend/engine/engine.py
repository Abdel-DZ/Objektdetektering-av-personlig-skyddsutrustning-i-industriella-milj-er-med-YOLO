# backend/engine/engine.py

# ------------------------------------------------------------
# SAFETY ENGINE PIPELINE
# Full end-to-end safety evaluation for each frame.
# ------------------------------------------------------------

import cv2
import tempfile
import os
import base64
import time
import json
import logging
from datetime import datetime
from typing import List, Dict, Any

from realtime.camera import Camera
from realtime.pipeline import Pipeline

from .objects import extract_objects_from_yolo
from .objects import match_objects
from .frame_state import build_frame_state
from .alerts import evaluate_all_alerts
from .ppe import check_ppe_for_person, load_required_ppe

logger = logging.getLogger(__name__)

# ------------------------------------------------------------
# LAZY IMPORT FOR INCIDENT SERVICE
# Avoids circular imports at module load time
# ------------------------------------------------------------
_incident_service = None

def get_incident_service():
    global _incident_service
    if _incident_service is None:
        from application.services.incident_service import IncidentService
        _incident_service = IncidentService()
    return _incident_service


# ------------------------------------------------------------
# LAZY IMPORT FOR STATS REPOSITORY
# Avoids circular imports at module load time
# ------------------------------------------------------------
_stats_repo = None

def get_stats_repo():
    global _stats_repo
    if _stats_repo is None:
        from infrastructure.repositories.stats_repository_impl import StatsRepositoryImpl
        from infrastructure.persistence.db import get_db
        _stats_repo = StatsRepositoryImpl(next(get_db()))
    return _stats_repo


# ------------------------------------------------------------
# FRONTEND ALERT COOLDOWN TRACKER
# Prevents duplicate alerts from being sent to frontend
# Key: "person_id:alert_type", Value: last timestamp sent
# ------------------------------------------------------------
_frontend_alert_timestamps: Dict[str, float] = {}
FRONTEND_COOLDOWN_SECONDS = 30


# ------------------------------------------------------------
# LOAD ACTIVE PPE PROFILE FROM SETTINGS
# Returns active profile name and required_ppe list
# ------------------------------------------------------------
def load_active_profile() -> Dict[str, Any]:
    try:
        settings_path = os.path.join(os.path.dirname(__file__), "..", "settings.json")
        with open(settings_path) as f:
            settings = json.load(f)

        profiles = settings.get("PPE_PROFILES", {})
        active = profiles.get("active_profile", "default")
        profile = profiles.get("profiles", {}).get(active)

        if not profile:
            logger.warning(f"PPE profile '{active}' not found, falling back to default.")
            return {"active_profile": "default", "required_ppe": ["helmet", "vest"]}

        required = profile.get("required_ppe", [])
        if not required:
            logger.warning("PPE profile has empty required_ppe, falling back to default.")
            return {"active_profile": "default", "required_ppe": ["helmet", "vest"]}

        return {
            "active_profile": active,
            "profile_name": profile.get("name", active),
            "required_ppe": required
        }

    except FileNotFoundError:
        logger.error("settings.json not found, falling back to default PPE profile.")
        return {"active_profile": "default", "required_ppe": ["helmet", "vest"]}

    except json.JSONDecodeError:
        logger.error("settings.json is malformed, falling back to default PPE profile.")
        return {"active_profile": "default", "required_ppe": ["helmet", "vest"]}

    except Exception as e:
        logger.error(f"Unexpected error loading PPE profile: {e}, falling back to default.")
        return {"active_profile": "default", "required_ppe": ["helmet", "vest"]}


def run_safety_engine(detections, model=None, static_zones=None):
    objects = extract_objects_from_yolo(detections, model)
    relations = match_objects(objects)
    frame_state = build_frame_state(objects, relations)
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
        frame_alerts = run_safety_engine(detections)

        for alert in frame_alerts:
            alerts.append({
                "frame": frame_index,
                "type": getattr(alert, "type", None),
                "severity": getattr(alert, "severity", None),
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


# LIVE FRAME PROVIDER

camera = Camera(0)
live_yolo = Pipeline()
frame_counter = 0
last_time = time.time()


def get_live_frame():
    """
    Captures a single frame from the live camera,
    runs YOLO inference, and returns a base64-encoded JPEG
    PLUS properly formatted persons, alerts, fps, frame_id for LiveView.
    """
    global frame_counter, last_time

    frame = camera.read()
    if frame is None:
        return None

    # Run YOLO inference
    results = live_yolo.run(frame)

    # ------------------------------------------------------------
    # EXTRACT OBJECTS WITH DEEPSORT STABLE IDS
    # Pass id_map from pipeline to replace YOLO IDs with stable DeepSORT IDs
    # ------------------------------------------------------------
    objects = extract_objects_from_yolo(results, live_yolo.model, live_yolo.id_map)

    # If no objects, skip relations and alerts to avoid crashes
    if not objects:
        alerts = []
        relations = []
    else:
        relations = match_objects(objects)
        frame_state = build_frame_state(objects, relations)
        alerts = evaluate_all_alerts(frame_state)

    # ------------------------------------------------------------
    # LOAD ACTIVE PROFILE — used for PPE status table
    # ------------------------------------------------------------
    active_profile = load_active_profile()
    required_ppe = active_profile.get("required_ppe", ["helmet", "vest"])

    # ------------------------------------------------------------
    # FORMAT PERSONS — include per-item PPE status for table
    # ------------------------------------------------------------
    persons = []
    for obj in objects:
        if obj["class"] != "person":
            continue

        missing = check_ppe_for_person(obj["id"], relations, required_ppe)
        ppe_status = {item: (item not in missing) for item in required_ppe}

        persons.append({
            "id": obj["id"],
            "x": float(obj["x"]),
            "y": float(obj["y"]),
            "w": float(obj["w"]),
            "h": float(obj["h"]),
            "label": str(obj["label"]),
            "ppe": len(missing) == 0,
            "ppe_status": ppe_status,
            "missing_ppe": missing,
        })

    # ------------------------------------------------------------
    # INCIDENT MANAGEMENT — COOLDOWN + DATABASE PERSISTENCE
    # Only forwards NEW incidents to frontend, skips active ones
    # Now includes green/yellow PPE alerts based on actual PPE status
    # ------------------------------------------------------------
    new_alerts = []
    try:
        service = get_incident_service()
        person_ids_with_violations = set()
        now = time.time()

        # First — add all critical/danger/warning alerts from evaluate_all_alerts
        for alert in alerts:
            person_id = str(alert.get("person_id", "unknown"))
            alert_type = alert.get("type", "unknown")
            severity = alert.get("severity", "warning")
            description = alert.get("description", "Safety alert")
            frontend_key = f"{person_id}:{alert_type}"

            # Only add to new_alerts if incident is NEW
            incident = service.handle_incident(
                person_id=person_id,
                type=alert_type,
                severity=severity,
                description=description,
                frame_id=frame_counter
            )

            if incident is not None:
                # Check cooldown
                last_sent = _frontend_alert_timestamps.get(frontend_key, 0)
                if now - last_sent >= FRONTEND_COOLDOWN_SECONDS:
                    new_alerts.append(alert)
                    _frontend_alert_timestamps[frontend_key] = now

            person_ids_with_violations.add(frontend_key)

        # Second — add green/yellow PPE alerts for each person
        # Check if person actually has all PPE before sending green alert
        for person in persons:
            person_id = str(person["id"])
            ppe_key = f"{person_id}:ppe_status"

            # Check cooldown for PPE alerts
            last_sent = _frontend_alert_timestamps.get(ppe_key, 0)
            if now - last_sent < FRONTEND_COOLDOWN_SECONDS:
                continue

            if person["ppe"] == True:
                # Person has ALL required PPE — send GREEN alert
                new_alerts.append({
                    "person_id": person_id,
                    "type": "compliance_restored",
                    "severity": "info",
                    "description": f"Person {person_id} — All PPE compliant",
                    "frame_id": frame_counter,
                })
                _frontend_alert_timestamps[ppe_key] = now

            else:
                # Person is missing PPE — send YELLOW alert
                missing_str = ", ".join(person["missing_ppe"])
                new_alerts.append({
                    "person_id": person_id,
                    "type": "ppe_violation",
                    "severity": "warning",
                    "description": f"Person ID:{person_id} missing: {missing_str}",
                    "frame_id": frame_counter,
                })
                _frontend_alert_timestamps[ppe_key] = now

        # Clean up old resolved incidents
        from application.services.incident_service import _active_incidents
        for key in list(_active_incidents.keys()):
            if key not in person_ids_with_violations:
                pid, atype = key.split(":", 1)
                service.resolve_incident(pid, atype)
                _frontend_alert_timestamps.pop(f"{pid}:{atype}", None)

    except Exception as e:
        logger.error(f"Incident management error: {e}")
        new_alerts = alerts

    # ------------------------------------------------------------
    # TRACK DAILY FRAME COUNTS FOR SAFETY % IN DONUT CHART
    # A frame is compliant if no persons have violations
    # ------------------------------------------------------------
    try:
        today = datetime.utcnow().date().isoformat()
        is_compliant = len(alerts) == 0
        get_stats_repo().update_frame_counts(today, is_compliant)
    except Exception as e:
        logger.error(f"Failed to update frame counts: {e}")

    # Format only NEW alerts for frontend
    formatted_alerts = []
    for idx, alert in enumerate(new_alerts):
        formatted_alerts.append({
            "id": f"alert_{frame_counter}_{idx}",
            "severity": str(alert.get("severity", "info")),
            "description": str(alert.get("description", "Safety alert")),
            "timestamp": float(time.time() * 1000),
            "frame_id": int(frame_counter),
            "person_id": str(alert.get("person_id", "unknown")),
        })

    # Use YOLO annotated frame
    annotated_frame = results[0].plot()
    ret, buffer = cv2.imencode(".jpg", annotated_frame)
    if not ret:
        return None

    encoded = base64.b64encode(buffer).decode("utf-8")

    # Calculate FPS
    current_time = time.time()
    fps = 1.0 / (current_time - last_time) if (current_time - last_time) > 0 else 0
    last_time = current_time

    frame_counter += 1

    return {
        "frame": encoded,
        "persons": persons,
        "frame_id": int(frame_counter),
        "fps": round(fps, 1),
        "alerts": formatted_alerts,
        "ppe_profile": active_profile,
    }