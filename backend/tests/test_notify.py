# tests/test_notify.py
# Alarm notifications without a real mail server or Teams.

import time
from datetime import datetime

import pytest

from engine.notify import Notifier, build_message, should_notify


def wait_done(n, timeout=10):
    end = time.time() + timeout
    while time.time() < end:
        done = n.drain()
        if done:
            return done
        time.sleep(0.01)
    return []


ALARM = {"person_id": 4, "missing": ["vest"], "started_at": datetime(2026, 12, 4, 13, 29),
         "ai_verdict": "confirmed", "ai_reason": "Saknar väst."}

CFG = {"enabled": True, "only_confirmed": True, "email_enabled": True,
       "email_to": ["a@example.com"], "teams_enabled": True,
       "teams_webhook_url": "https://example.com/hook", "max_per_hour": 30}


@pytest.fixture
def smtp(monkeypatch):
    monkeypatch.setenv("SMTP_HOST", "localhost")


def test_should_notify_rules():
    assert should_notify("confirmed", True)
    assert not should_notify("rejected", False)
    for v in (None, "unsure", "error"):
        assert not should_notify(v, True)
        assert should_notify(v, False)


def test_message_text():
    subject, body = build_message(ALARM)
    assert subject == "PPE-larm: Person 4 saknar väst"
    assert "13:29" in body and "Bekräftat av AI: Saknar väst." in body


def test_sends_on_both_channels(smtp):
    sent = []
    n = Notifier(send_email_fn=lambda to, s, b: sent.append(("email", to)),
                 send_teams_fn=lambda url, s, b: sent.append(("teams", url)))
    n.configure(CFG)
    assert n.submit(1, ALARM) == "queued"
    done = wait_done(n)
    assert done == [{"key": 1, "status": "sent", "detail": "email ok, teams ok"}]
    assert sorted(sent) == [("email", ["a@example.com"]), ("teams", "https://example.com/hook")]


def test_rejected_and_unconfigured_are_skipped(monkeypatch):
    monkeypatch.delenv("SMTP_HOST", raising=False)
    n = Notifier(send_email_fn=lambda *a: None, send_teams_fn=lambda *a: None)
    n.configure({**CFG, "teams_enabled": False})
    assert n.channels() == []          # e-mail on, but no SMTP server
    assert n.submit(1, ALARM) == "skipped"
    n.configure(CFG)
    assert n.submit(2, {**ALARM, "ai_verdict": "rejected"}) == "skipped"
    n.configure({**CFG, "enabled": False})
    assert n.submit(3, ALARM) == "skipped"


def test_partial_failure_and_limit(smtp):
    def bad_teams(*a):
        raise RuntimeError("Teams svarade 400")

    n = Notifier(send_email_fn=lambda *a: None, send_teams_fn=bad_teams)
    n.configure({**CFG, "max_per_hour": 1})
    assert n.submit(1, ALARM) == "queued"
    assert n.submit(2, ALARM) == "limit"
    done = wait_done(n)
    assert done[0]["status"] == "sent" and done[0]["detail"] == "email ok, teams fel"
    assert "Teams svarade 400" in n.last_error


def test_settings_repository_round_trip():
    from infrastructure.persistence.db import Base, SessionLocal, engine
    from domain.entities.notification_settings import NotificationSettings  # noqa: F401
    from infrastructure.repositories.notification_settings_repository_impl import (
        NotificationSettingsRepository)
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        repo = NotificationSettingsRepository(db)
        assert repo.get()["enabled"] is False
        cfg = repo.update({"enabled": True, "email_to": ["a@x.se", "b@x.se"], "bogus": 1})
        assert cfg["enabled"] is True and cfg["email_to"] == ["a@x.se", "b@x.se"]
    finally:
        db.close()
