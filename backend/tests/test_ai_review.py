# tests/test_ai_review.py
# AI review of alarms without calling Claude: fake ask/client.

import time

import numpy as np
import pytest

from engine.ai_review import AlarmReviewer, HourlyLimit, crop_person


class Clock:
    def __init__(self):
        self.t = 1000.0

    def __call__(self):
        return self.t


def wait_done(reviewer, n=1, timeout=30):
    out, end = [], time.time() + timeout
    while len(out) < n and time.time() < end:
        out += reviewer.drain()
        time.sleep(0.01)
    return out


@pytest.fixture
def key(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")


def test_hourly_limit_rolls_over():
    clock = Clock()
    lim = HourlyLimit(2, clock=clock)
    assert lim.allow() and lim.allow()
    assert not lim.allow()
    assert lim.used() == 2
    clock.t += 3600
    assert lim.allow()
    assert lim.used() == 1


def test_off_and_no_key(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_AUTH_TOKEN", raising=False)
    calls = []
    r = AlarmReviewer(enabled=False, ask=lambda *a: calls.append(a))
    assert r.submit(1, b"jpg", ["helmet"]) == "off"
    r.configure(True, None, 10)
    assert r.status() == "no_key"
    assert r.submit(1, b"jpg", ["helmet"]) == "no_key"
    assert calls == []


def test_review_round_trip(key):
    def fake_ask(client, model, jpeg, missing):
        assert client == "client" and jpeg == b"jpg" and missing == ["helmet"]
        return {"verdict": "rejected", "missing": [], "reason": "Bär hjälm."}

    r = AlarmReviewer(enabled=True, client_factory=lambda: "client", ask=fake_ask)
    assert r.submit(7, b"jpg", ["helmet"]) == "queued"
    done = wait_done(r)
    assert done == [{"key": 7, "verdict": "rejected", "missing": [], "reason": "Bär hjälm."}]
    assert r.last_error is None


def test_limit_and_no_image(key):
    r = AlarmReviewer(enabled=True, max_per_hour=1, client_factory=lambda: None,
                      ask=lambda *a: {"verdict": "confirmed", "missing": ["helmet"], "reason": "x"})
    assert r.submit(1, None, ["helmet"]) == "no_image"
    assert r.submit(1, b"jpg", ["helmet"]) == "queued"
    assert r.submit(2, b"jpg", ["helmet"]) == "limit"


def test_error_never_raises(key):
    def boom(*a):
        raise RuntimeError("network down")

    r = AlarmReviewer(enabled=True, client_factory=lambda: None, ask=boom)
    r.submit(3, b"jpg", ["vest"])
    done = wait_done(r)
    assert done[0]["verdict"] == "error"
    assert r.last_error


def test_crop_person_clips_to_frame():
    cv2 = pytest.importorskip("cv2")
    if not isinstance(getattr(cv2, "__version__", None), str):
        pytest.skip("cv2 is stubbed in this environment")
    frame = np.zeros((480, 640, 3), dtype=np.uint8)
    jpeg = crop_person(frame, (600, 400, 100, 200))
    assert jpeg is not None and jpeg[:2] == b"\xff\xd8"
    assert crop_person(frame, (700, 500, 10, 10)) is None
