# Tests for the per-person compliance log

from datetime import datetime, timedelta

from engine.person_log import ComplianceLog, format_period

T0 = datetime(2026, 12, 4, 7, 42)


def at(minutes):
    return T0 + timedelta(minutes=minutes)


def bad(pid, missing=("helmet",)):
    return {"id": pid, "violation": True, "missing": list(missing)}


def ok(pid):
    return {"id": pid, "violation": False, "missing": []}


def events(log, persons, minutes):
    return [e["event"] for e in log.update(persons, now=at(minutes))]


def test_one_period_even_if_person_leaves_and_returns():
    log = ComplianceLog(min_compliant_frames=3)
    assert events(log, [bad(7)], 0) == ["violation_started"]
    assert events(log, [bad(7)], 1) == []
    assert events(log, [], 10) == []            # out of view
    assert events(log, [bad(7)], 30) == []      # back, still no helmet: no new alarm
    assert len(log.periods) == 1 and log.is_open(7)


def test_period_closes_only_after_several_compliant_frames():
    log = ComplianceLog(min_compliant_frames=3)
    events(log, [bad(7)], 0)
    assert events(log, [ok(7)], 93) == []
    assert events(log, [ok(7)], 93) == []
    assert events(log, [ok(7)], 93) == ["compliance_restored"]
    period = log.periods[0]
    assert period["ended_by"] == "compliant"
    assert format_period(period) == "without helmet 07:42-09:15"


def test_unconfirmed_missing_item_breaks_the_compliant_streak():
    log = ComplianceLog(min_compliant_frames=2)
    events(log, [bad(7)], 0)
    events(log, [ok(7)], 1)
    events(log, [{"id": 7, "violation": False, "missing": ["helmet"]}], 1)
    assert events(log, [ok(7)], 2) == []
    assert events(log, [ok(7)], 2) == ["compliance_restored"]


def test_compliant_person_reported_once_per_day():
    log = ComplianceLog(min_compliant_frames=1)
    assert events(log, [ok(3)], 0) == ["first_compliant"]
    assert events(log, [ok(3)], 5) == []


def test_new_day_closes_open_periods():
    log = ComplianceLog(min_compliant_frames=1)
    events(log, [bad(7)], 0)
    events(log, [bad(7)], 60)
    out = log.update([], now=at(24 * 60))
    assert [e["event"] for e in out] == ["day_closed"]
    assert out[0]["period"]["ended_at"] == at(60)
    assert not log.is_open(7) and log.periods == []


def test_temporary_ids_are_ignored():
    log = ComplianceLog()
    assert events(log, [bad(-5)], 0) == []


def test_periods_are_stored():
    class Repo:
        def __init__(self):
            self.rows = {}

        def open(self, period):
            self.rows[1] = dict(period)
            return 1

        def close(self, record_id, ended_at, ended_by, missing):
            self.rows[record_id].update(ended_at=ended_at, ended_by=ended_by, missing=missing)

    repo = Repo()
    log = ComplianceLog(min_compliant_frames=1, repo=repo)
    events(log, [bad(7, ["helmet"])], 0)
    events(log, [bad(7, ["vest"])], 1)
    events(log, [ok(7)], 2)
    assert repo.rows[1]["ended_by"] == "compliant"
    assert repo.rows[1]["missing"] == ["helmet", "vest"]
