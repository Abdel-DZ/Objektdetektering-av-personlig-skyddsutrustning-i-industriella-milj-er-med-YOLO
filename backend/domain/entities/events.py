# backend/domain/entities/event.py

# ------------------------------------------------------------
# EVENTS DATABASE MODEL
# Stores system events such as logins, actions and system activity.
# ------------------------------------------------------------

from sqlalchemy import Column, Integer, String, DateTime
from datetime import datetime
from infrastructure.persistence.db import Base


class Event(Base):
    __tablename__ = "events"

    # Primary key
    id = Column(Integer, primary_key=True, index=True)

    # Event type (login, logout, alert_triggered, etc.)
    type = Column(String, index=True)

    # Optional user ID
    user_id = Column(Integer, index=True)

    # Description text
    description = Column(String)

    # Timestamp
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
