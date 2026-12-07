# engine/camera_worker.py

# ------------------------------------------------------------
# LIVE CAMERAS — ONE BACKGROUND WORKER PER CAMERA
# Every enabled camera (table "cameras") is processed all the time in
# its own thread, also when nobody has it open in the browser: alarms,
# the per-person log, AI review and notifications never depend on a
# viewer. The browser only picks which camera's picture it shows.
#
# Per camera: video source, YOLO + tracker (Pipeline), alert filter,
# person log (person numbers are per camera and per day).
# Shared: AI reviewer, notifier, incident service, daily frame counts.
#
# Events (alarms, AI answers, notification results) of all cameras go
# to one numbered event list; each browser connection reads what is
# new since its last look (events_since).
# ------------------------------------------------------------

import base64
import logging
import os
import threading
import time
from collections import deque
from datetime import datetime

import cv2

from realtime.camera import Camera
from realtime.pipeline import Pipeline

from .ai_review import AlarmReviewer, crop_person
from .alerts import evaluate_all_alerts
from .drawing import draw_boxes
from .frame_state import build_frame_state
from .notify import Notifier
from .objects import extract_objects_from_yolo, match_objects
from .person_log import ComplianceLog, format_period
from .ppe import check_ppe_for_person
from .settings import (get_ai_review_settings, get_alert_settings, get_detection_settings,
                       load_active_profile)
from .temporal import AlertDebouncer

logger = logging.getLogger(__name__)

FRONTEND_COOLDOWN_SECONDS = 30
RECONNECT_SECONDS = 3
OVERVIEW_WINDOW_SECONDS = 2    # overview counts = highest of the last 2 seconds


# ------------------------------------------------------------
# EVENT LIST (all cameras)
# ------------------------------------------------------------
_events = deque(maxlen=1000)
_event_seq = 0
_event_lock = threading.Lock()


def publish(kind, data):
    global _event_seq
    with _event_lock:
        _event_seq += 1
        _events.append({"seq": _event_seq, "kind": kind, "data": data})


def events_since(seq):
    """New events after `seq` -> (events, newest seq)."""
    with _event_lock:
        return [e for e in _events if e["seq"] > seq], _event_seq


def cursor_for_recent_alerts(n=30):
    """A cursor that replays the last n alarms to a new browser connection."""
    with _event_lock:
        alerts = [e["seq"] for e in _events if e["kind"] == "alert"]
        if len(alerts) <= n:
            return 0
        return alerts[-n - 1]


# ------------------------------------------------------------
# SHARED SERVICES (lazy, so importing this module loads nothing heavy)
# ------------------------------------------------------------
_incident_service = None
_incident_lock = threading.Lock()   # one DB session shared by all cameras


def get_incident_service():
    global _incident_service
    if _incident_service is None:
        from application.services.incident_service import IncidentService
        _incident_service = IncidentService()
    return _incident_service


_stats_repo = None
FRAME_COUNT_FLUSH_SECONDS = 5
_frame_counts = {"day": None, "total": 0, "compliant": 0, "last_flush": time.time(),
                 "cams": {}}     # camera id -> [total, compliant]
_frame_lock = threading.Lock()


def get_stats_repo():
    global _stats_repo
    if _stats_repo is None:
        from infrastructure.repositories.stats_repository_impl import StatsRepositoryImpl
        from infrastructure.persistence.db import get_db
        _stats_repo = StatsRepositoryImpl(next(get_db()))
    return _stats_repo


def _count_frame(is_compliant: bool, camera_id=None):
    """Daily frame counts (donut chart), written in bulk every few seconds:
    one commit per frame cost ~0.35 s on SQLite."""
    today = datetime.utcnow().date().isoformat()
    with _frame_lock:
        c = _frame_counts
        if c["day"] not in (None, today):
            _flush_frame_counts()      # the day changed: close yesterday
        c["day"] = today
        c["total"] += 1
        c["compliant"] += 1 if is_compliant else 0
        if camera_id is not None:
            cam = c["cams"].setdefault(camera_id, [0, 0])
            cam[0] += 1
            cam[1] += 1 if is_compliant else 0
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
        for cam_id, (total, compliant) in c["cams"].items():
            repo.add_camera_frames(c["day"], cam_id, total, compliant)
    except Exception as e:
        logger.error(f"Failed to update frame counts: {e}")
    c["total"] = c["compliant"] = 0
    c["cams"] = {}


# AI review (ai_review.py) — one reviewer for all cameras
_reviewer = None


def get_reviewer() -> AlarmReviewer:
    global _reviewer
    cfg = get_ai_review_settings()
    if _reviewer is None:
        _reviewer = AlarmReviewer(cfg["enabled"], cfg["model"], cfg["max_per_hour"])
    else:
        _reviewer.configure(cfg["enabled"], cfg["model"], cfg["max_per_hour"])
    return _reviewer


# Notifications (notify.py) — settings in the database
_notifier = None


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


# Finished AI reviews / sends are routed to the worker that owns the
# period: only that worker's thread touches its period and its database
# session.
_owner_by_key = {}   # period key -> CameraWorker


def _route_results():
    for kind, source in (("ai", _reviewer), ("notify", _notifier)):
        if source is None:
            continue
        for r in source.drain():
            worker = _owner_by_key.get(r["key"])
            if worker is not None:
                worker.inbox.append((kind, r))


def parse_source(source):
    """"0" -> 0 (USB camera index); everything else stays a string."""
    s = str(source).strip()
    return int(s) if s.isdigit() else s


# ------------------------------------------------------------
# ONE CAMERA
# ------------------------------------------------------------
class CameraWorker:
    def __init__(self, camera_id, name, source, ppe_profile=None, sahi=None):
        self.camera_id = camera_id
        self.name = name
        self.ppe_profile = ppe_profile   # None = global profile
        self.sahi = sahi                 # "on" | "off" | None = global
        self.source = parse_source(source)
        self.is_file = isinstance(self.source, str) and os.path.isfile(self.source)

        self.lock = threading.Lock()   # pipeline is not used while settings change
        self.camera = None
        self.pipeline = None
        self.person_log = None
        self.debouncer = AlertDebouncer(**get_alert_settings())
        self.alert_ts = {}             # frontend cooldown per "person:type"
        self.periods = {}              # period key -> period (waiting for AI / send)
        self.inbox = deque()           # finished AI reviews / sends for this camera

        self.frame_counter = 0
        self.last_time = time.time()
        self.latest = None             # last processed picture for the browser
        self.recent = deque()          # (time, persons, violations) of the last seconds
        self.status = "starting"       # starting | running | error | stopped
        self.error = None

        self._stop = threading.Event()
        self.thread = None

    # -------------------- lifecycle --------------------
    def start(self):
        self.thread = threading.Thread(target=self._run, name=f"camera-{self.camera_id}",
                                       daemon=True)
        self.thread.start()

    def stop(self, timeout=10):
        self._stop.set()
        if self.thread is not None:
            self.thread.join(timeout)
        self.status = "stopped"

    def det(self):
        """Detection settings for this camera (its own SAHI choice)."""
        det = get_detection_settings()
        if self.sahi in ("on", "off"):
            det["sahi"] = {**det["sahi"], "enabled": self.sahi == "on"}
        return det

    def set_options(self, ppe_profile, sahi):
        self.ppe_profile = ppe_profile
        if sahi != self.sahi:
            self.sahi = sahi
            if self.pipeline is not None:
                with self.lock:
                    self.pipeline.apply_settings(self.det())

    def _remember_counts(self, persons, now):
        self.recent.append((now, len(persons), sum(1 for p in persons if not p.get("ppe"))))
        while self.recent and now - self.recent[0][0] > OVERVIEW_WINDOW_SECONDS:
            self.recent.popleft()

    def overview(self, now=None):
        """Small summary + latest picture for the all-cameras view.
        The counts are the highest of the last seconds: the model sometimes
        misses a person in a single picture, which showed as "0 pers."."""
        now = now or time.time()
        latest = self.latest or {}
        recent = [r for r in list(self.recent) if now - r[0] <= OVERVIEW_WINDOW_SECONDS]
        return {**self.info(), "frame": latest.get("frame"),
                "persons": max((r[1] for r in recent), default=0),
                "violations": max((r[2] for r in recent), default=0)}

    def info(self):
        return {"status": self.status, "error": self.error,
                "fps": (self.latest or {}).get("fps"),
                "device": getattr(self.pipeline, "device_label", None)}

    def _open(self):
        if self.camera is not None:
            self.camera.release()
        self.camera = Camera(self.source)
        if not self.camera.cap.isOpened():
            raise RuntimeError("Kan inte öppna kamerakällan")

    def _run(self):
        try:
            self.pipeline = Pipeline(det=self.det())
            self.person_log = self._make_person_log()
        except Exception as e:
            logger.error(f"Camera {self.camera_id}: could not start: {e}")
            self.status, self.error = "error", f"Kunde inte starta: {e}"
            return

        while not self._stop.is_set():
            try:
                if self.camera is None or not self.camera.cap.isOpened():
                    self._open()
                started = time.time()
                with self.lock:
                    ok = self._process_one()
                if ok:
                    self.status, self.error = "running", None
                    self._throttle(started)
                elif self.is_file:
                    self.camera.cap.set(cv2.CAP_PROP_POS_FRAMES, 0)   # test video: loop
                else:
                    raise RuntimeError("Ingen bild från kameran")
            except Exception as e:
                if self.error != str(e):
                    logger.error(f"Camera {self.camera_id} ({self.name}): {e}")
                self.status, self.error = "error", str(e)
                if self.camera is not None:
                    self.camera.release()
                    self.camera = None
                self._stop.wait(RECONNECT_SECONDS)

        if self.camera is not None:
            self.camera.release()

    def _throttle(self, started):
        """Analyse at most max_fps frames per second on this camera."""
        max_fps = float(get_detection_settings().get("max_fps") or 0)
        if max_fps <= 0 or self.camera is None:
            return
        deadline = started + 1.0 / max_fps
        cap = self.camera.cap
        if self.is_file:
            # Test video: skip frames so it still plays at normal speed
            video_fps = cap.get(cv2.CAP_PROP_FPS) or 25
            for _ in range(max(0, round(video_fps / max_fps) - 1)):
                cap.grab()
            self._stop.wait(max(0.0, deadline - time.time()))
            return
        # Live camera: throw away the frames we skip, so the next one is fresh
        while time.time() < deadline and not self._stop.is_set():
            if not cap.grab():
                break

    def _make_person_log(self):
        repo = None
        try:
            from infrastructure.repositories.person_compliance_repository_impl import (
                PersonComplianceRepository)
            from infrastructure.persistence.db import get_db
            repo = PersonComplianceRepository(next(get_db()))
            repo.close_all_open("restart", camera_id=self.camera_id)
            # After a restart, continue today's numbering on this camera
            today = datetime.now().date().isoformat()
            self.pipeline.reid_gallery.next_id = repo.max_person_id(today, self.camera_id) + 1
        except Exception as e:
            logger.error(f"Person log storage unavailable, keeping it in memory: {e}")
            repo = None
        min_frames = get_alert_settings().get("min_frames", 5)
        return ComplianceLog(min_compliant_frames=min_frames, repo=repo, camera_id=self.camera_id)

    # -------------------- AI review / notifications --------------------
    def _alarm(self, period):
        return {"person_id": period["person_id"], "camera_name": self.name,
                "missing": list(period["missing"]), "started_at": period["started_at"],
                "ai_verdict": period.get("ai_verdict"), "ai_reason": period.get("ai_reason")}

    def _notify(self, period):
        if get_notifier().submit(period["key"], self._alarm(period)) == "queued":
            period["notify_status"] = "pending"
            self.periods[period["key"]] = period
            _owner_by_key[period["key"]] = self

    def _review_new_periods(self, log_events, persons, frame):
        reviewer = get_reviewer()
        boxes = {str(p["id"]): (p["x"], p["y"], p["w"], p["h"]) for p in persons}
        for ev in log_events:
            if ev["event"] != "violation_started":
                continue
            period = ev["period"]
            box = boxes.get(str(ev["person_id"]))
            jpeg = crop_person(frame, box) if box else None
            if reviewer.submit(period["key"], jpeg, period["missing"]) == "queued":
                period["ai_verdict"] = "pending"
                self.periods[period["key"]] = period
                _owner_by_key[period["key"]] = self
            else:
                self._notify(period)   # no AI answer coming: decide now

    def _handle_inbox(self):
        repo = getattr(self.person_log, "repo", None)
        while self.inbox:
            kind, r = self.inbox.popleft()
            period = self.periods.get(r["key"])
            if period is None:
                continue
            if kind == "ai":
                period["ai_verdict"], period["ai_reason"] = r["verdict"], r["reason"]
                if repo is not None and period.get("record_id") is not None:
                    try:
                        repo.set_ai_result(period["record_id"], r["verdict"], r["reason"])
                    except Exception as e:
                        logger.error(f"Failed to store AI review: {e}")
                publish("ai_review", {"period_key": r["key"], "camera_id": self.camera_id,
                                      "person_id": str(period["person_id"]),
                                      "verdict": r["verdict"], "reason": r["reason"]})
                self._notify(period)
            else:
                period["notify_status"] = r["status"]
                if repo is not None and period.get("record_id") is not None:
                    try:
                        repo.set_notified(period["record_id"], r["status"], r["detail"],
                                          datetime.now())
                    except Exception as e:
                        logger.error(f"Failed to store notification result: {e}")
                publish("notification", {"period_key": r["key"], "camera_id": self.camera_id,
                                         "status": r["status"], "detail": r["detail"]})
            if period.get("ai_verdict") != "pending" and period.get("notify_status") != "pending":
                self.periods.pop(r["key"], None)
                _owner_by_key.pop(r["key"], None)

    # -------------------- one frame --------------------
    def _process_one(self) -> bool:
        frame = self.camera.read()
        if frame is None:
            return False
        fc = self.frame_counter
        pipeline = self.pipeline

        results = pipeline.run(frame)
        objects = extract_objects_from_yolo(results, pipeline.model, pipeline.id_map)
        if not objects:
            alerts, relations = [], []
        else:
            relations = match_objects(objects)
            alerts = evaluate_all_alerts(build_frame_state(objects, relations, fc))

        # Temporal filter: only alerts seen in N consecutive frames count
        alerts, active_keys = self.debouncer.update(alerts)

        active_profile = load_active_profile(self.ppe_profile)
        required_ppe = active_profile.get("required_ppe", ["helmet", "vest"])

        persons = []
        for obj in objects:
            if obj["class"] != "person":
                continue
            missing = check_ppe_for_person(obj["id"], relations, required_ppe)
            confirmed = self.debouncer.is_active(f"{obj['id']}:ppe_missing")
            persons.append({
                "id": obj["id"],
                "x": float(obj["x"]), "y": float(obj["y"]),
                "w": float(obj["w"]), "h": float(obj["h"]),
                "label": str(obj["label"]),
                "ppe": not confirmed,
                "ppe_status": {item: (item not in missing) for item in required_ppe},
                "missing_ppe": missing,
            })

        # Per-person log: one period per person while PPE is missing
        log_events = []
        try:
            log_events = self.person_log.update([
                {"id": p["id"], "violation": not p["ppe"], "missing": p["missing_ppe"]}
                for p in persons])
        except Exception as e:
            logger.error(f"Person log error: {e}")

        try:
            self._review_new_periods(log_events, persons, frame)
            _route_results()
            self._handle_inbox()
        except Exception as e:
            logger.error(f"AI review / notification error: {e}")

        new_alerts = self._incidents(alerts, active_keys, log_events, fc)
        _count_frame(len(alerts) == 0, self.camera_id)

        stamp = time.time() * 1000
        for idx, alert in enumerate(new_alerts):
            publish("alert", {
                "id": f"alert_{self.camera_id}_{fc}_{idx}",
                "camera_id": self.camera_id,
                "camera_name": self.name,
                "severity": str(alert.get("severity", "info")),
                "description": str(alert.get("description", "Safety alert")),
                "timestamp": float(stamp),
                "frame_id": int(fc),
                "person_id": str(alert.get("person_id", "unknown")),
                "period_key": alert.get("period_key"),
                "ai_verdict": alert.get("ai_verdict"),
                "notify_status": alert.get("notify_status"),
            })

        try:
            # orig_img = the picture the boxes belong to; our person numbers
            picture = draw_boxes(getattr(results[0], "orig_img", frame), objects, persons)
        except Exception as e:
            logger.error(f"Drawing boxes failed: {e}")
            picture = results[0].plot()
        ok, buffer = cv2.imencode(".jpg", picture)
        now = time.time()
        fps = 1.0 / (now - self.last_time) if now > self.last_time else 0
        self.last_time = now
        self.frame_counter += 1
        self._remember_counts(persons, now)
        if ok:
            self.latest = {
                "camera_id": self.camera_id,
                "frame": base64.b64encode(buffer).decode("utf-8"),
                "persons": persons,
                "frame_id": int(self.frame_counter),
                "fps": round(fps, 1),
                "ppe_profile": active_profile,
                "ai_status": get_reviewer().status(),
            }
        return True

    def _incidents(self, alerts, active_keys, log_events, fc):
        """Incidents in the database + which alarms the browser gets."""
        from application.services.incident_service import _active_incidents
        cam = self.camera_id
        new_alerts = []
        with _incident_lock:
            try:
                service = get_incident_service()
                now = time.time()
                for alert in alerts:
                    pid = str(alert.get("person_id", "unknown"))
                    atype = alert.get("type", "unknown")
                    incident = service.handle_incident(
                        person_id=pid, type=atype,
                        severity=alert.get("severity", "warning"),
                        description=alert.get("description", "Safety alert"),
                        frame_id=fc, camera_id=cam)
                    # PPE alarms come from the person log (once per period)
                    if atype == "ppe_missing":
                        continue
                    key = f"{pid}:{atype}"
                    if incident is not None and now - self.alert_ts.get(key, 0) >= FRONTEND_COOLDOWN_SECONDS:
                        new_alerts.append(alert)
                        self.alert_ts[key] = now

                for ev in log_events:
                    pid = str(ev["person_id"])
                    if ev["event"] == "violation_started":
                        p = ev["period"]
                        new_alerts.append({
                            "person_id": pid, "type": "ppe_violation", "severity": "warning",
                            "description": f"Person {pid} missing: {', '.join(p['missing'])} "
                                           f"since {p['started_at'].strftime('%H:%M')}",
                            "period_key": p["key"], "ai_verdict": p.get("ai_verdict"),
                            "notify_status": p.get("notify_status")})
                    elif ev["event"] == "compliance_restored":
                        new_alerts.append({
                            "person_id": pid, "type": "compliance_restored", "severity": "info",
                            "description": f"Person {pid} — All PPE compliant "
                                           f"(was {format_period(ev['period'])})"})
                    elif ev["event"] == "first_compliant":
                        new_alerts.append({
                            "person_id": pid, "type": "compliance_restored", "severity": "info",
                            "description": f"Person {pid} — All PPE compliant"})
                    if ev["event"] in ("compliance_restored", "day_closed"):
                        service.resolve_incident(pid, "ppe_missing", camera_id=cam)
                        self.alert_ts.pop(f"{pid}:ppe_missing", None)

                # Resolve this camera's incidents whose alert is gone
                prefix = f"{cam}/"
                for key in list(_active_incidents.keys()):
                    if not key.startswith(prefix):
                        continue
                    local = key[len(prefix):]
                    if local in active_keys:
                        continue
                    pid, atype = local.split(":", 1)
                    # Missing PPE stays one incident while the period is open,
                    # even while the person is out of view
                    if atype == "ppe_missing" and self._period_open(pid):
                        continue
                    service.resolve_incident(pid, atype, camera_id=cam)
                    self.alert_ts.pop(local, None)
            except Exception as e:
                logger.error(f"Incident management error (camera {cam}): {e}")
        return new_alerts

    def _period_open(self, pid) -> bool:
        try:
            return self.person_log.is_open(int(pid))
        except (TypeError, ValueError):
            return False


# ------------------------------------------------------------
# ALL CAMERAS
# ------------------------------------------------------------
_workers = {}
_workers_lock = threading.Lock()


def _camera_rows():
    from infrastructure.persistence.db import SessionLocal
    from infrastructure.repositories.camera_repository_impl import CameraRepository
    db = SessionLocal()
    try:
        repo = CameraRepository(db)
        repo.ensure_default(get_detection_settings().get("camera_source", 0))
        return [(c.id, c.name, c.source, c.enabled, c.ppe_profile, c.sahi)
                for c in repo.list()]
    finally:
        db.close()


def start_cameras():
    """Start a worker for every enabled camera (backend start-up)."""
    try:
        from infrastructure.persistence.db import SessionLocal
        from infrastructure.repositories.person_compliance_repository_impl import (
            PersonComplianceRepository)
        db = SessionLocal()
        try:
            PersonComplianceRepository(db).close_all_open("restart")
        finally:
            db.close()
    except Exception as e:
        logger.error(f"Could not close periods left open: {e}")
    for cam_id, name, source, enabled, ppe_profile, sahi in _camera_rows():
        if enabled:
            _start(cam_id, name, source, ppe_profile, sahi)


def _start(cam_id, name, source, ppe_profile=None, sahi=None):
    with _workers_lock:
        old = _workers.pop(cam_id, None)
    if old is not None:
        old.stop()
    worker = CameraWorker(cam_id, name, source, ppe_profile, sahi)
    with _workers_lock:
        _workers[cam_id] = worker
    worker.start()


def reload_camera(cam_id):
    """After the camera was added / changed / deleted in the app."""
    rows = {r[0]: r for r in _camera_rows()}
    row = rows.get(cam_id)
    if row is None or not row[3]:
        stop_camera(cam_id)
        return
    worker = get_worker(cam_id)
    if worker is not None and str(worker.source) == str(parse_source(row[2])) \
            and worker.status != "error":
        worker.name = row[1]         # renamed / new options: keep running
        worker.set_options(row[4], row[5])
        return
    _start(row[0], row[1], row[2], row[4], row[5])


def stop_camera(cam_id):
    with _workers_lock:
        worker = _workers.pop(cam_id, None)
    if worker is not None:
        worker.stop()


def stop_all():
    for cam_id in list(_workers):
        stop_camera(cam_id)
    with _frame_lock:
        _flush_frame_counts()


def get_worker(cam_id):
    return _workers.get(cam_id)


def camera_info(cam_id):
    worker = get_worker(cam_id)
    return worker.info() if worker else {"status": "stopped", "error": None,
                                         "fps": None, "device": None}


def apply_live_settings():
    """Apply changed detection settings to every running camera."""
    for worker in list(_workers.values()):
        if worker.pipeline is not None:
            with worker.lock:        # not while a frame is being processed
                worker.pipeline.apply_settings(worker.det())


def live_device_label():
    """Device of the running cameras, e.g. "GPU: NVIDIA ..."; None if none runs."""
    for worker in list(_workers.values()):
        label = getattr(worker.pipeline, "device_label", None)
        if label:
            return label
    return None
