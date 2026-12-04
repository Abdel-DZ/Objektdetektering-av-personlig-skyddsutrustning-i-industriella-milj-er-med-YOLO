# backend/infrastructure/repositories/notification_settings_repository_impl.py

# ------------------------------------------------------------
# NOTIFICATION SETTINGS REPOSITORY (single row, id = 1)
# ------------------------------------------------------------

from sqlalchemy.orm import Session

from domain.entities.notification_settings import NotificationSettings

FIELDS = ("enabled", "only_confirmed", "email_enabled", "email_to",
          "teams_enabled", "teams_webhook_url", "max_per_hour")


class NotificationSettingsRepository:
    def __init__(self, db: Session):
        self.db = db

    def _row(self):
        row = self.db.get(NotificationSettings, 1)
        if row is None:
            row = NotificationSettings(id=1, enabled=False, only_confirmed=True,
                                       email_enabled=False, email_to="",
                                       teams_enabled=False, teams_webhook_url="",
                                       max_per_hour=30)
            self.db.add(row)
            self.db.commit()
        return row

    def get(self) -> dict:
        row = self._row()
        cfg = {f: getattr(row, f) for f in FIELDS}
        cfg["email_to"] = [e.strip() for e in (row.email_to or "").split(",") if e.strip()]
        return cfg

    def update(self, changes: dict) -> dict:
        row = self._row()
        for key, value in changes.items():
            if key not in FIELDS or value is None:
                continue
            if key == "email_to":
                value = ",".join(value)
            setattr(row, key, value)
        self.db.commit()
        return self.get()
