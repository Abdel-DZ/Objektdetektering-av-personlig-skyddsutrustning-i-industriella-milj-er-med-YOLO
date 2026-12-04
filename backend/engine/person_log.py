# engine/person_log.py

# ------------------------------------------------------------
# PER-PERSON COMPLIANCE LOG (ONE DAY)
# Turns frame-by-frame PPE results into periods per person:
#   "Person 7 without helmet 07:42 - 09:15"
#
# - A period OPENS when a violation is confirmed (temporal filter).
# - It stays open while the person is out of view: walking away and
#   coming back without a helmet is the same period, no new alarm.
# - It CLOSES only when the person is seen WEARING everything required
#   for `min_compliant_frames` frames in a row (one lucky frame is not
#   enough), or when the day ends.
#
# update() returns events the caller turns into alerts:
#   violation_started   -> one yellow alert per period
#   compliance_restored -> one green alert, period closed
#   first_compliant     -> one green alert per person per day
#   day_closed          -> period closed by the new day (no alert)
# ------------------------------------------------------------

import itertools
from datetime import datetime

# Period keys are unique across all cameras (AI review and notification
# results are matched to their period by key)
_period_keys = itertools.count(1)


class ComplianceLog:
    def __init__(self, min_compliant_frames=5, repo=None, now_fn=datetime.now, camera_id=None):
        self.min_compliant_frames = max(1, int(min_compliant_frames))
        self.repo = repo          # optional storage, see PersonComplianceRepository
        self.now_fn = now_fn
        self.camera_id = camera_id
        self.day = None
        self._reset(self.now_fn().date())

    def _reset(self, day):
        self.day = day
        self.open = {}            # person id -> open period dict
        self.streak = {}          # person id -> compliant frames in a row
        self.greeted = set()      # persons already reported compliant today
        self.periods = []         # every period of the day (open and closed)

    def _close(self, pid, ended_at, ended_by):
        period = self.open.pop(pid)
        period["ended_at"] = ended_at
        period["ended_by"] = ended_by
        if self.repo is not None and period.get("record_id") is not None:
            self.repo.close(period["record_id"], ended_at, ended_by, period["missing"])
        return period

    def update(self, persons, now=None):
        """
        persons: [{"id", "violation": bool (confirmed), "missing": [...]}]
        Returns a list of events (dicts with "event", "person_id", "period").
        """
        now = now or self.now_fn()
        events = []

        # New day: close what is still open, then start from scratch
        if now.date() != self.day:
            for pid in list(self.open):
                last = self.open[pid]["last_violation_at"]
                events.append({"event": "day_closed", "person_id": pid,
                               "period": self._close(pid, last, "day_end")})
            self._reset(now.date())

        for p in persons:
            try:
                pid = int(p["id"])
            except (TypeError, ValueError):
                continue
            if pid < 0:
                continue  # temporary id, not confirmed by the tracker yet
            missing = list(p.get("missing") or [])

            if p.get("violation"):
                self.streak[pid] = 0
                period = self.open.get(pid)
                if period is None:
                    period = {"key": next(_period_keys), "person_id": pid,
                              "camera_id": self.camera_id, "day": self.day.isoformat(),
                              "missing": missing, "started_at": now,
                              "last_violation_at": now, "ended_at": None,
                              "ended_by": None, "record_id": None,
                              "ai_verdict": None, "ai_reason": None}
                    if self.repo is not None:
                        period["record_id"] = self.repo.open(period)
                    self.open[pid] = period
                    self.periods.append(period)
                    events.append({"event": "violation_started", "person_id": pid,
                                   "period": period})
                else:
                    period["last_violation_at"] = now
                    for item in missing:
                        if item not in period["missing"]:
                            period["missing"].append(item)

            elif not missing:
                # Everything required is visible on the person this frame
                self.streak[pid] = self.streak.get(pid, 0) + 1
                if self.streak[pid] < self.min_compliant_frames:
                    continue
                if pid in self.open:
                    events.append({"event": "compliance_restored", "person_id": pid,
                                   "period": self._close(pid, now, "compliant")})
                    self.greeted.add(pid)
                elif pid not in self.greeted:
                    self.greeted.add(pid)
                    events.append({"event": "first_compliant", "person_id": pid,
                                   "period": None})
            else:
                # Something missing but not confirmed yet: neither way
                self.streak[pid] = 0

        return events

    def is_open(self, pid) -> bool:
        return pid in self.open


def format_period(period) -> str:
    """'without helmet, vest 07:42-09:15' (end omitted while open)."""
    start = period["started_at"].strftime("%H:%M")
    end = period["ended_at"].strftime("%H:%M") if period.get("ended_at") else "now"
    return f"without {', '.join(period['missing'])} {start}-{end}"
