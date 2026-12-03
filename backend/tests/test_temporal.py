from engine.temporal import AlertDebouncer

WARN = {"person_id": "1", "type": "ppe_missing", "severity": "warning"}
CRIT = {"person_id": "2", "type": "machine_risk_zone", "severity": "critical"}


def run(debouncer, frames):
    return [debouncer.update(f) for f in frames]


def test_warning_needs_consecutive_frames():
    d = AlertDebouncer(min_frames=3, critical_min_frames=1, grace_frames=0)
    out = run(d, [[WARN], [WARN], [], [WARN], [WARN], [WARN]])
    confirmed = [len(c) for c, _ in out]
    assert confirmed == [0, 0, 0, 0, 0, 1]


def test_critical_is_faster():
    d = AlertDebouncer(min_frames=5, critical_min_frames=1)
    confirmed, active = d.update([CRIT])
    assert confirmed == [CRIT] and "2:machine_risk_zone" in active


def test_alert_survives_short_gap_then_clears():
    d = AlertDebouncer(min_frames=1, grace_frames=2)
    d.update([WARN])
    assert "1:ppe_missing" in d.update([])[1]
    assert "1:ppe_missing" in d.update([])[1]
    assert "1:ppe_missing" not in d.update([])[1]
