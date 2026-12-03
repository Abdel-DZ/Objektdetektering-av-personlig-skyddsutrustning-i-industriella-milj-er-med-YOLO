# engine/temporal.py

# ------------------------------------------------------------
# TEMPORAL ALERT FILTER
# A single-frame detection miss or false positive should not trigger
# (or clear) an alert. An alert is confirmed only after it has been
# seen in N consecutive frames, and it stays active until it has been
# absent for more than `grace_frames` frames.
# ------------------------------------------------------------


def alert_key(alert) -> str:
    return f"{alert.get('person_id', 'unknown')}:{alert.get('type', 'unknown')}"


class AlertDebouncer:
    def __init__(self, min_frames=5, critical_min_frames=2, grace_frames=3):
        self.min_frames = max(1, int(min_frames))
        # Critical alerts (person in machine zone) must react faster
        self.critical_min_frames = max(1, int(critical_min_frames))
        self.grace_frames = max(0, int(grace_frames))

        self._seen = {}       # key -> consecutive frames seen
        self._missing = {}    # key -> consecutive frames missing (confirmed keys only)
        self._confirmed = set()

    def _required(self, alert) -> int:
        if alert.get("severity") == "critical":
            return self.critical_min_frames
        return self.min_frames

    def update(self, alerts):
        """
        Feed this frame's raw alerts.
        Returns (confirmed_alerts, active_keys):
          confirmed_alerts - alerts from this frame that are confirmed
          active_keys      - every confirmed key, including ones in their grace period
        """
        present = {}
        for alert in alerts:
            present.setdefault(alert_key(alert), alert)

        confirmed_alerts = []
        for key, alert in present.items():
            self._seen[key] = self._seen.get(key, 0) + 1
            self._missing.pop(key, None)
            if key in self._confirmed or self._seen[key] >= self._required(alert):
                self._confirmed.add(key)
                confirmed_alerts.append(alert)

        # Keys not seen this frame
        for key in list(self._seen):
            if key in present:
                continue
            if key in self._confirmed:
                self._missing[key] = self._missing.get(key, 0) + 1
                if self._missing[key] > self.grace_frames:
                    self._confirmed.discard(key)
                    self._missing.pop(key, None)
                    self._seen.pop(key, None)
            else:
                # Not confirmed yet: streak broken, start over
                self._seen.pop(key, None)

        return confirmed_alerts, set(self._confirmed)

    def is_active(self, key) -> bool:
        return key in self._confirmed
