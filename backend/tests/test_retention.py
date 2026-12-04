from datetime import date, datetime

import pytest

from infrastructure.persistence.db import Base, engine, SessionLocal, ensure_schema
import domain.entities.users  # noqa: F401
from domain.entities.daily_summary import DailySummary
from domain.entities.incident import Incident
from domain.entities.person_compliance import PersonCompliance
from domain.entities.stats_daily import CameraStatsDaily, StatsDaily
from engine import retention

TODAY = date(2026, 12, 4)


@pytest.fixture
def db(monkeypatch):
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    ensure_schema()
    monkeypatch.setattr(retention, "retention_days", lambda: 90)
    s = SessionLocal()
    yield s
    s.close()


def period(db, day, person, missing, minutes, cam=1):
    start = datetime.fromisoformat(f"{day}T08:00:00")
    db.add(PersonCompliance(day=day, person_id=person, camera_id=cam, missing=missing,
                            started_at=start,
                            ended_at=start.replace(minute=minutes), ended_by="resolved"))


def incident(db, day, person, cam=1, severity="warning"):
    db.add(Incident(person_id=str(person), camera_id=cam, type="ppe_missing", severity=severity,
                    description=f"Person ID:{person} missing helmet", frame_id=1,
                    started_at=datetime.fromisoformat(f"{day}T08:00:00"), duration_seconds=60))


def test_old_days_become_anonymous_totals(db):
    period(db, "2026-01-10", 3, "helmet,vest", 30)
    period(db, "2026-01-10", 3, "helmet", 10)            # same person again
    period(db, "2026-01-10", 4, "vest", 5)
    incident(db, "2026-01-10", 3)
    period(db, "2026-11-30", 7, "helmet", 20)            # recent: stays
    incident(db, "2026-11-30", 7)
    db.commit()

    res = retention.summarize_and_delete(db, today=TODAY)
    assert (res["days"], res["periods"], res["incidents"]) == (1, 3, 1)

    # Detailed rows of the old day are gone, the recent ones are kept
    assert [r.day for r in db.query(PersonCompliance)] == ["2026-11-30"]
    assert db.query(Incident).count() == 1

    rows = {(r.category, r.item): r for r in db.query(DailySummary)}
    assert (rows[("ppe", "helmet")].count, rows[("ppe", "helmet")].persons) == (2, 1)
    assert (rows[("ppe", "vest")].count, rows[("ppe", "vest")].persons) == (2, 2)
    assert rows[("ppe", "helmet")].seconds == 40 * 60
    assert rows[("incident", "ppe_missing|warning")].count == 1
    # No person numbers anywhere in the summary
    assert not hasattr(DailySummary, "person_id")

    # Running again changes nothing (no double counting)
    assert retention.summarize_and_delete(db, today=TODAY)["days"] == 0
    assert rows[("ppe", "helmet")].count == db.query(DailySummary).filter(
        DailySummary.item == "helmet").one().count


def test_trend_same_before_and_after_deletion(db):
    period(db, "2026-01-10", 3, "helmet,vest", 30)
    period(db, "2026-01-10", 4, "vest", 5)
    period(db, "2026-01-11", 1, "helmet,vest", 10)   # one person, two items
    period(db, "2026-01-11", 2, "helmet", 10)
    period(db, "2026-01-11", 5, "vest", 10)
    period(db, "2026-11-30", 7, "helmet", 20)
    period(db, "2026-11-30", 8, "helmet", 20, cam=2)
    incident(db, "2026-01-10", 3)
    db.add(StatsDaily(date="2026-01-10", total_frames=100, compliant_frames=80,
                      total_alerts=0, critical_alerts=0, warnings=0))
    db.add(CameraStatsDaily(date="2026-11-30", camera_id=2, total_frames=10, compliant_frames=5))
    db.commit()

    before = retention.trend(db, 12, today=TODAY)
    retention.summarize_and_delete(db, today=TODAY)
    after = retention.trend(db, 12, today=TODAY)

    jan = next(m for m in after if m["month"] == "2026-01")
    assert jan["persons_without_ppe"] == 2 + 3
    assert jan["by_item"] == {"helmet": 1 + 2, "vest": 2 + 2}
    assert jan["incidents"] == 1 and jan["compliance_pct"] == 80.0
    nov = next(m for m in after if m["month"] == "2026-11")
    assert nov["persons_without_ppe"] == 2
    assert [m["month"] for m in after][0] == "2026-01" and len(after) == 12
    assert next(m for m in after if m["month"] == "2026-05")["compliance_pct"] is None
    for b, a in zip(before, after):
        assert (b["periods"], b["by_item"], b["incidents"], b["persons_without_ppe"]) == \
               (a["periods"], a["by_item"], a["incidents"], a["persons_without_ppe"])

    cam2 = retention.trend(db, 12, camera_id=2, today=TODAY)
    nov2 = next(m for m in cam2 if m["month"] == "2026-11")
    assert nov2["persons_without_ppe"] == 1 and nov2["compliance_pct"] == 50.0


def test_retention_days_limits(monkeypatch):
    monkeypatch.undo()
    import engine.settings as settings
    for value, expected in ((3, 7), (90, 90), (99999, 3650), ("x", 90)):
        monkeypatch.setattr(settings, "get_settings",
                            lambda v=value: {"PRIVACY": {"retention_days": v}})
        assert retention.retention_days() == expected
