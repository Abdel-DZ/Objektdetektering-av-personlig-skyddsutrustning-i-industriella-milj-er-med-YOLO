# backend/domain/entities/incident.py

# ------------------------------------------------------------
# INCIDENT DATABASE MODEL
# Stores safety incidents detected by the AI engine.
# ------------------------------------------------------------

from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime
from datetime import datetime
from infrastructure.persistence.db import Base


class Incident(Base):
    __tablename__ = "incidents"

    # Primary key identifier
    id = Column(Integer, primary_key=True, index=True)

    # Person involved in the incident
    person_id = Column(String, index=True)

    # Incident type (ppe_missing, machine_proximity, zone_violation)
    type = Column(String, index=True)

    # Severity level (warning, danger, critical)
    severity = Column(String, index=True)

    # Description text
    description = Column(String)

    # Frame where incident was first detected
    frame_id = Column(Integer)

    # Incident lifecycle timestamps
    started_at = Column(DateTime, default=datetime.utcnow, index=True)
    ended_at = Column(DateTime, nullable=True)

    # Duration in seconds (calculated when incident is resolved)
    duration_seconds = Column(Float, nullable=True)

    # Whether the incident has been resolved
    resolved = Column(Boolean, default=False, index=True)