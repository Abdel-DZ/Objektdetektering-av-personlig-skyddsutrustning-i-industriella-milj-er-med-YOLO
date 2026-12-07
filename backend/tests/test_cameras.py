import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from infrastructure.persistence.db import Base, engine, SessionLocal, ensure_schema
from domain.entities.users import User  # noqa: F401  (register table)
import domain.entities.incident  # noqa: F401
import domain.entities.camera  # noqa: F401
import domain.entities.person_compliance  # noqa: F401
import domain.entities.stats_daily  # noqa: F401
from dto.user_dto import CreateUserDTO
from infrastructure.repositories.user_repository_impl import UserRepositoryImpl
from infrastructure.repositories.camera_repository_impl import CameraRepository
from api.auth_api import router as auth_router
from api.camera_api import router as camera_router
from application.services.incident_service import incident_key
from engine.camera_worker import (cursor_for_recent_alerts, events_since, parse_source,
                                  publish)
from engine.notify import build_message


@pytest.fixture(scope="module")
def client():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    ensure_schema()
    db = SessionLocal()
    repo = UserRepositoryImpl(db)
    repo.create_user(CreateUserDTO(email="admin@test.se", password="secret1",
                                   full_name="Admin", role="admin"))
    repo.create_user(CreateUserDTO(email="op@test.se", password="secret2",
                                   full_name="Op", role="operator"))
    db.close()
    app = FastAPI()
    app.include_router(auth_router)
    app.include_router(camera_router)
    return TestClient(app)


def login(client, email, password):
    res = client.post("/auth/login", json={"email": email, "password": password})
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


def test_default_camera_created_once():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        repo = CameraRepository(db)
        for c in repo.list():
            repo.delete(c.id)
        repo.ensure_default(0)
        repo.ensure_default(0)
        cams = repo.list()
        assert [(c.name, c.source) for c in cams] == [("Kamera 1", "0")]
        repo.delete(cams[0].id)
    finally:
        db.close()


def test_camera_crud_and_roles(client):
    admin = login(client, "admin@test.se", "secret1")
    op = login(client, "op@test.se", "secret2")

    res = client.post("/cameras", json={"name": " Lager ", "source": "rtsp://u:p@cam/1"},
                      headers=admin)
    assert res.status_code == 200
    cam = res.json()
    assert cam["name"] == "Lager" and cam["source"] == "rtsp://u:p@cam/1"
    assert cam["status"] == "stopped"

    # Operators see the camera but not its address (may contain a password)
    listed = client.get("/cameras", headers=op).json()
    assert listed["can_edit"] is False
    assert "source" not in listed["cameras"][0]
    assert client.post("/cameras", json={"name": "x", "source": "0"}, headers=op).status_code == 403
    assert client.delete(f"/cameras/{cam['id']}", headers=op).status_code == 403

    assert client.post("/cameras", json={"name": "  ", "source": "0"}, headers=admin).status_code == 422
    assert client.post("/cameras", json={"name": "x"}, headers=admin).status_code == 422

    res = client.put(f"/cameras/{cam['id']}", json={"name": "Lastkaj", "enabled": False},
                     headers=admin)
    assert res.json()["name"] == "Lastkaj" and res.json()["enabled"] is False

    assert client.delete(f"/cameras/{cam['id']}", headers=admin).status_code == 200
    assert client.delete(f"/cameras/{cam['id']}", headers=admin).status_code == 404
    assert client.put("/cameras/9999", json={"name": "y"}, headers=admin).status_code == 404


def test_incident_keys_are_per_camera():
    assert incident_key(4, "helmet") == "4:helmet"
    assert incident_key(4, "helmet", 2) == "2/4:helmet"
    assert incident_key(4, "helmet", 1) != incident_key(4, "helmet", 2)


def test_parse_source():
    assert parse_source("0") == 0
    assert parse_source(" 1 ") == 1
    assert parse_source("rtsp://cam/1") == "rtsp://cam/1"
    assert parse_source("C:/videos/a.mp4") == "C:/videos/a.mp4"


def test_event_bus_replays_recent_alerts():
    _, start = events_since(10**9)
    for i in range(5):
        publish("alert", {"id": f"a{i}"})
    publish("ai_review", {"period_key": 1})
    events, cursor = events_since(start)
    assert [e["data"].get("id") for e in events] == ["a0", "a1", "a2", "a3", "a4", None]
    assert events_since(cursor)[0] == []
    # A new browser gets (at most) the last n alarms
    replay, _ = events_since(cursor_for_recent_alerts(n=2))
    assert [e["data"]["id"] for e in replay if e["kind"] == "alert"] == ["a3", "a4"]


def test_message_names_the_camera():
    from datetime import datetime
    subject, body = build_message({"person_id": 4, "missing": ["vest"], "camera_name": "Lager",
                                   "started_at": datetime(2026, 1, 2, 7, 42),
                                   "ai_verdict": "confirmed", "ai_reason": None})
    assert subject == "PPE-larm: Lager: Person 4 saknar väst"
    assert body.startswith("Lager: Person 4 saknar väst sedan 07:42")


def test_per_camera_settings(client):
    admin = login(client, "admin@test.se", "secret1")
    cam = client.post("/cameras", json={"name": "Bygge", "source": "0"}, headers=admin).json()
    assert cam["ppe_profile"] == "global" and cam["sahi"] == "default"

    res = client.put(f"/cameras/{cam['id']}", json={"ppe_profile": "construction", "sahi": "on"},
                     headers=admin).json()
    assert res["ppe_profile"] == "construction" and res["sahi"] == "on"
    assert client.put(f"/cameras/{cam['id']}", json={"ppe_profile": "nope"},
                      headers=admin).status_code == 422

    # Back to the global settings
    res = client.put(f"/cameras/{cam['id']}", json={"ppe_profile": "global", "sahi": "default"},
                     headers=admin).json()
    assert res["ppe_profile"] == "global" and res["sahi"] == "default"

    over = client.get("/cameras/overview", headers=login(client, "op@test.se", "secret2")).json()
    row = next(c for c in over["cameras"] if c["id"] == cam["id"])
    assert row["status"] == "stopped" and row["persons"] == 0 and row["frame"] is None
    client.delete(f"/cameras/{cam['id']}", headers=admin)


def test_worker_settings_follow_camera():
    from engine.camera_worker import CameraWorker
    from engine.settings import get_detection_settings, load_active_profile
    w = CameraWorker(1, "A", "0", ppe_profile=None, sahi="on")
    assert w.det()["sahi"]["enabled"] is True
    w.set_options("construction", "off")
    assert w.det()["sahi"]["enabled"] is False
    w.set_options(None, None)
    assert w.det()["sahi"]["enabled"] == get_detection_settings()["sahi"]["enabled"]
    assert load_active_profile("construction")["active_profile"] == "construction"


def test_frame_counts_per_camera():
    from engine import camera_worker as cw
    from infrastructure.repositories.stats_repository_impl import StatsRepositoryImpl
    Base.metadata.create_all(bind=engine)
    with cw._frame_lock:
        cw._flush_frame_counts()
    for ok in (True, True, False):
        cw._count_frame(ok, camera_id=7)
    cw._count_frame(False, camera_id=8)
    with cw._frame_lock:
        day = cw._frame_counts["day"]
        cw._flush_frame_counts()
    db = SessionLocal()
    try:
        row = StatsRepositoryImpl(db).get_camera_stats(day, 7)
        assert (row.total_frames, row.compliant_frames) == (3, 2)
        row = StatsRepositoryImpl(db).get_camera_stats(day, 8)
        assert (row.total_frames, row.compliant_frames) == (1, 0)
    finally:
        db.close()


class _FakeCap:
    def __init__(self, fps=25, grab_time=0.0):
        self.grabs, self.fps, self.grab_time = 0, fps, grab_time

    def grab(self):
        import time
        time.sleep(self.grab_time)
        self.grabs += 1
        return True

    def get(self, prop):
        return self.fps


def _throttled_worker(is_file, cap):
    from types import SimpleNamespace
    from engine.camera_worker import CameraWorker
    w = CameraWorker(1, "A", "0")
    w.is_file = is_file
    w.camera = SimpleNamespace(cap=cap)
    return w


def test_frame_cap_live_camera(monkeypatch):
    import time
    import engine.camera_worker as cw
    monkeypatch.setattr(cw, "get_detection_settings", lambda: {"max_fps": 10})
    cap = _FakeCap(grab_time=0.01)   # camera delivers a frame every 10 ms
    w = _throttled_worker(False, cap)
    start = time.time()
    w._throttle(start)
    took = time.time() - start
    assert 0.09 <= took < 0.2        # waits until 1/10 s has passed
    assert cap.grabs >= 5            # and drops the frames it skips


def test_frame_cap_video_file_keeps_speed(monkeypatch):
    import time
    import engine.camera_worker as cw
    monkeypatch.setattr(cw, "get_detection_settings", lambda: {"max_fps": 5})
    cap = _FakeCap(fps=25)
    w = _throttled_worker(True, cap)
    w._throttle(time.time())
    assert cap.grabs == 4            # 25 fps video at 5/s: every 5th frame


def test_no_cap(monkeypatch):
    import time
    import engine.camera_worker as cw
    monkeypatch.setattr(cw, "get_detection_settings", lambda: {"max_fps": 0})
    cap = _FakeCap()
    w = _throttled_worker(False, cap)
    start = time.time()
    w._throttle(start)
    assert cap.grabs == 0 and time.time() - start < 0.05


def test_overview_counts_survive_one_missed_picture():
    from engine.camera_worker import CameraWorker
    w = CameraWorker(1, "A", "0")
    two = [{"id": 1, "ppe": True}, {"id": 2, "ppe": False}]
    w._remember_counts(two, now=100.0)
    w._remember_counts([], now=100.5)          # model missed both in one picture
    over = w.overview(now=100.6)
    assert (over["persons"], over["violations"]) == (2, 1)
    # After the window the empty pictures count again
    w._remember_counts([], now=103.0)
    assert w.overview(now=103.0)["persons"] == 0


def test_picture_labels_use_our_person_number():
    from engine.drawing import person_label
    assert person_label({"id": 5, "conf": 0.874}) == "id:5 person 0.87"
    assert person_label({"id": -900, "conf": 0.4}) == "person 0.40"   # not confirmed yet
    assert person_label({"id": "12", "conf": 0.5}) == "id:12 person 0.50"  # re-ID off: text id
