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
import threading
from datetime import datetime
from typing import List, Dict, Any

from realtime.camera import Camera
from realtime.pipeline import Pipeline

from .objects import extract_objects_from_yolo
from .objects import match_objects
from .frame_state import build_frame_state
from .alerts import evaluate_all_alerts
from .ppe import check_ppe_for_person
from .settings import (load_active_profile, get_detection_settings, get_alert_settings,
                       get_ai_review_settings)
from .temporal import AlertDebouncer
from .person_log import ComplianceLog, format_period
from .ai_review import AlarmReviewer, crop_person
from .notify import Notifier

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

# Temporal filter for the live stream (created on first use from settings)
_debouncer = None


def get_debouncer() -> AlertDebouncer:
    global _debouncer
    if _debouncer is None:
        _debouncer = AlertDebouncer(**get_alert_settings())
    return _debouncer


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


# LIVE FRAME PROVIDER

# Camera and model are opened on first use, not at import time, so that
# importing this module (e.g. for video upload or tests) doesn't grab the
# webcam or load YOLO.
_camera = None
_live_yolo = None
_person_log = None
frame_counter = 0
last_time = time.time()


def _get_live_resources():
    global _camera, _live_yolo
    if _camera is None:
        _camera = Camera(get_detection_settings()["camera_source"])
    if _live_yolo is None:
        _live_yolo = Pipeline()
        _start_person_log(_live_yolo)
    return _camera, _live_yolo


def _start_person_log(pipeline):
    """Per-person compliance log, stored in the database when possible."""
    global _person_log
    repo = None
    try:
        from infrastructure.repositories.person_compliance_repository_impl import (
            PersonComplianceRepository)
        from infrastructure.persistence.db import get_db
        repo = PersonComplianceRepository(next(get_db()))
        repo.close_all_open("restart")
        # After a restart, continue today's numbering instead of reusing ids
        today = datetime.now().date().isoformat()
        pipeline.reid_gallery.next_id = repo.max_person_id(today) + 1
    except Exception as e:
        logger.error(f"Person log storage unavailable, keeping it in memory: {e}")
        repo = None
    min_frames = get_alert_settings().get("min_frames", 5)
    _person_log = ComplianceLog(min_compliant_frames=min_frames, repo=repo)


def get_person_log():
    return _person_log


# ------------------------------------------------------------
# AI REVIEW — Claude checks one crop per new PPE period (ai_review.py)
# ------------------------------------------------------------
_reviewer = None
_periods_by_key = {}   # period key -> period dict, waiting for a review


def get_reviewer() -> AlarmReviewer:
    global _reviewer
    cfg = get_ai_review_settings()
    if _reviewer is None:
        _reviewer = AlarmReviewer(cfg["enabled"], cfg["model"], cfg["max_per_hour"])
    else:
        _reviewer.configure(cfg["enabled"], cfg["model"], cfg["max_per_hour"])
    return _reviewer


def _review_new_periods(log_events, persons, frame):
    """Send a crop of each person whose PPE period just started."""
    reviewer = get_reviewer()
    boxes = {str(p["id"]): (p["x"], p["y"], p["w"], p["h"]) for p in persons}
    for ev in log_events:
        if ev["event"] != "violation_started":
            continue
        period = ev["period"]
        box = boxes.get(str(ev["person_id"]))
        jpeg = crop_person(frame, box) if box else None
        state = reviewer.submit(period["key"], jpeg, period["missing"])
        if state == "queued":
            period["ai_verdict"] = "pending"
            _periods_by_key[period["key"]] = period
        else:
            _notify(period)  # no AI answer coming: decide now


def _collect_reviews(person_log):
    """Finished reviews -> stored on the period (memory + database)."""
    if _reviewer is None:
        return []
    out = []
    for r in _reviewer.drain():
        period = _periods_by_key.pop(r["key"], None)
        if period is None:
            continue
        period["ai_verdict"], period["ai_reason"] = r["verdict"], r["reason"]
        repo = getattr(person_log, "repo", None)
        if repo is not None and period.get("record_id") is not None:
            try:
                repo.set_ai_result(period["record_id"], r["verdict"], r["reason"])
            except Exception as e:
                logger.error(f"Failed to store AI review: {e}")
        out.append({"period_key": r["key"], "person_id": str(period["person_id"]),
                    "verdict": r["verdict"], "reason": r["reason"]})
        _notify(period)
    return out


# ------------------------------------------------------------
# NOTIFICATIONS — e-mail / Teams once per period (notify.py)
# Settings live in the database; the API calls reload_notifier()
# after a change.
# ------------------------------------------------------------
_notifier = None
_notify_by_key = {}   # period key -> period dict, waiting for the send result


def reload_notifier():
    from infrastructure.persistence.db import SessionLocal
    from infrastructure.repositories.notification_settings_repository_impl import (
        NotificationSettingsRepository)
    db = SessionLocal()
    try:
        get_notifier(load=False).configure(NotificationSettingsRepository(db).get())
    finally:
        db.close()


def get_notifier(load=True) -> Notifier:
    global _notifier
    if _notifier is None:
        _notifier = Notifier()
        if load:
            try:
                reload_notifier()
            except Exception as e:
                logger.error(f"Could not load notification settings: {e}")
    return _notifier


def _notify(period):
    alarm = {"person_id": period["person_id"], "missing": list(period["missing"]),
             "started_at": period["started_at"], "ai_verdict": period.get("ai_verdict"),
             "ai_reason": period.get("ai_reason")}
    if get_notifier().submit(period["key"], alarm) == "queued":
        period["notify_status"] = "pending"
        _notify_by_key[period["key"]] = period


def _collect_notifications(person_log):
    """Finished sends -> stored on the period (memory + database)."""
    if _notifier is None:
        return []
    out = []
    for r in _notifier.drain():
        period = _notify_by_key.pop(r["key"], None)
        if period is None:
            continue
        period["notify_status"] = r["status"]
        repo = getattr(person_log, "repo", None)
        if repo is not None and period.get("record_id") is not None:
            try:
                repo.set_notified(period["record_id"], r["status"], r["detail"], datetime.now())
            except Exception as e:
                logger.error(f"Failed to store notification result: {e}")
        out.append({"period_key": r["key"], "status": r["status"], "detail": r["detail"]})
    return out


def live_device_label():
    """What the running camera pipeline uses, e.g. "GPU: NVIDIA ...";
    None while no camera is running."""
    return getattr(_live_yolo, "device_label", None)


def apply_live_settings():
    """Apply changed detection settings to the running live pipeline."""
    if _live_yolo is not None:
        # Not while a frame is being processed (loads a model for SAHI)
        with _live_lock:
            _live_yolo.apply_settings()


# ------------------------------------------------------------
# DAILY FRAME COUNTS — kept in memory and written every few seconds.
# One database commit per frame cost ~0.35 s on SQLite (half the
# frame time on a CPU), so frames are counted here and flushed in bulk.
# ------------------------------------------------------------
FRAME_COUNT_FLUSH_SECONDS = 5
_frame_counts = {"day": None, "total": 0, "compliant": 0, "last_flush": time.time()}


def _count_frame(is_compliant: bool):
    today = datetime.utcnow().date().isoformat()
    c = _frame_counts
    if c["day"] not in (None, today):
        _flush_frame_counts()          # the day changed: close yesterday
    c["day"] = today
    c["total"] += 1
    c["compliant"] += 1 if is_compliant else 0
    if time.time() - c["last_flush"] >= FRAME_COUNT_FLUSH_SECONDS:
        _flush_frame_counts()


def _flush_frame_counts():
    c = _frame_counts
    c["last_flush"] = time.time()
    if not c["total"]:
        return
    try:
        repo = get_stats_repo()
        if c["compliant"]:
            repo.update_frame_counts(c["day"], True, c["compliant"])
        if c["total"] - c["compliant"]:
            repo.update_frame_counts(c["day"], False, c["total"] - c["compliant"])
    except Exception as e:
        logger.error(f"Failed to update frame counts: {e}")
    c["total"] = c["compliant"] = 0


# Several WebSocket clients (two tabs, React StrictMode) each call
# get_live_frame from their own thread. The camera, YOLO tracker and
# person log are shared, so only one frame may be processed at a time
# (parallel reads crashed the video decoder).
_live_lock = threading.Lock()


def get_live_frame():
    with _live_lock:
        return _get_live_frame_locked()


def _get_live_frame_locked():
    """
    Captures a single frame from the live camera,
    runs YOLO inference, and returns a base64-encoded JPEG
    PLUS properly formatted persons, alerts, fps, frame_id for LiveView.
    """
    global frame_counter, last_time

    camera, live_yolo = _get_live_resources()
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
        frame_state = build_frame_state(objects, relations, frame_counter)
        alerts = evaluate_all_alerts(frame_state)

    # ------------------------------------------------------------
    # TEMPORAL FILTER — only alerts seen in N consecutive frames count,
    # so one bad detection doesn't trigger or clear an incident
    # ------------------------------------------------------------
    debouncer = get_debouncer()
    alerts, active_keys = debouncer.update(alerts)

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
        # Person counts as non-compliant only once the violation is confirmed
        ppe_violation_confirmed = debouncer.is_active(f"{obj['id']}:ppe_missing")

        persons.append({
            "id": obj["id"],
            "x": float(obj["x"]),
            "y": float(obj["y"]),
            "w": float(obj["w"]),
            "h": float(obj["h"]),
            "label": str(obj["label"]),
            "ppe": not ppe_violation_confirmed,
            "ppe_status": ppe_status,
            "missing_ppe": missing,
        })

    # ------------------------------------------------------------
    # INCIDENT MANAGEMENT — COOLDOWN + DATABASE PERSISTENCE
    # Only forwards NEW incidents to frontend, skips active ones
    # Now includes green/yellow PPE alerts based on actual PPE status
    # ------------------------------------------------------------
    # ------------------------------------------------------------
    # PER-PERSON LOG — one period per person while PPE is missing,
    # even if they walk out of view and come back (re-identification)
    # ------------------------------------------------------------
    person_log = get_person_log()
    log_events = []
    if person_log is not None:
        try:
            log_events = person_log.update([
                {"id": p["id"], "violation": not p["ppe"], "missing": p["missing_ppe"]}
                for p in persons
            ])
        except Exception as e:
            logger.error(f"Person log error: {e}")

    # AI review: send new periods, collect finished answers
    ai_reviews = []
    try:
        _review_new_periods(log_events, persons, frame)
        ai_reviews = _collect_reviews(person_log)
    except Exception as e:
        logger.error(f"AI review error: {e}")
    notifications = []
    try:
        notifications = _collect_notifications(person_log)
    except Exception as e:
        logger.error(f"Notification error: {e}")

    def _ppe_period_open(pid) -> bool:
        try:
            return person_log is not None and person_log.is_open(int(pid))
        except (TypeError, ValueError):
            return False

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

            # PPE alerts come from the person log below (once per period)
            if alert_type == "ppe_missing" and person_log is not None:
                person_ids_with_violations.add(frontend_key)
                continue

            if incident is not None:
                # Check cooldown
                last_sent = _frontend_alert_timestamps.get(frontend_key, 0)
                if now - last_sent >= FRONTEND_COOLDOWN_SECONDS:
                    new_alerts.append(alert)
                    _frontend_alert_timestamps[frontend_key] = now

            person_ids_with_violations.add(frontend_key)

        # Second — yellow/green PPE alerts, once per period from the log
        for ev in log_events:
            pid = str(ev["person_id"])
            if ev["event"] == "violation_started":
                p = ev["period"]
                new_alerts.append({
                    "person_id": pid,
                    "type": "ppe_violation",
                    "severity": "warning",
                    "description": f"Person {pid} missing: {', '.join(p['missing'])} "
                                   f"since {p['started_at'].strftime('%H:%M')}",
                    "frame_id": frame_counter,
                    "period_key": p["key"],
                    "ai_verdict": p.get("ai_verdict"),
                    "notify_status": p.get("notify_status"),
                })
            elif ev["event"] == "compliance_restored":
                new_alerts.append({
                    "person_id": pid,
                    "type": "compliance_restored",
                    "severity": "info",
                    "description": f"Person {pid} — All PPE compliant "
                                   f"(was {format_period(ev['period'])})",
                    "frame_id": frame_counter,
                })
            elif ev["event"] == "first_compliant":
                new_alerts.append({
                    "person_id": pid,
                    "type": "compliance_restored",
                    "severity": "info",
                    "description": f"Person {pid} — All PPE compliant",
                    "frame_id": frame_counter,
                })
            if ev["event"] in ("compliance_restored", "day_closed"):
                service.resolve_incident(pid, "ppe_missing")
                _frontend_alert_timestamps.pop(f"{pid}:ppe_missing", None)

        # Without the person log: old behaviour, status every 30 s per person
        for person in (persons if person_log is None else []):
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
            # Resolve only after the violation has been gone longer than the grace period
            if key not in active_keys:
                pid, atype = key.split(":", 1)
                # Missing PPE stays one incident until the person is seen
                # wearing it again, even while they are out of view
                if atype == "ppe_missing" and _ppe_period_open(pid):
                    continue
                service.resolve_incident(pid, atype)
                _frontend_alert_timestamps.pop(f"{pid}:{atype}", None)

    except Exception as e:
        logger.error(f"Incident management error: {e}")
        new_alerts = alerts

    # ------------------------------------------------------------
    # TRACK DAILY FRAME COUNTS FOR SAFETY % IN DONUT CHART
    # A frame is compliant if no persons have violations
    # ------------------------------------------------------------
    _count_frame(len(alerts) == 0)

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
            "period_key": alert.get("period_key"),
            "ai_verdict": alert.get("ai_verdict"),
            "notify_status": alert.get("notify_status"),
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
        "ai_reviews": ai_reviews,
        "notifications": notifications,
        "ai_status": get_reviewer().status(),
    }