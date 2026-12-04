# backend/domain/entities/notification_settings.py

# ------------------------------------------------------------
# NOTIFICATION SETTINGS (one row)
# Kept in the database, not settings.json: recipients' e-mail
# addresses and the Teams webhook must never end up in git.
# ------------------------------------------------------------

from sqlalchemy import Boolean, Column, Integer, String

from infrastructure.persistence.db import Base


class NotificationSettings(Base):
    __tablename__ = "notification_settings"

    id = Column(Integer, primary_key=True)
    enabled = Column(Boolean, default=False)
    # Only alarms Claude confirmed (engine/ai_review.py)
    only_confirmed = Column(Boolean, default=True)
    email_enabled = Column(Boolean, default=False)
    email_to = Column(String, default="")          # comma separated
    teams_enabled = Column(Boolean, default=False)
    teams_webhook_url = Column(String, default="")
    max_per_hour = Column(Integer, default=30)
