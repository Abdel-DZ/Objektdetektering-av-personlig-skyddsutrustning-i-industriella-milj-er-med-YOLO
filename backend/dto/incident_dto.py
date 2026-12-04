# backend/dto/incident_dto.py

# ------------------------------------------------------------
# INCIDENT DTO
# Data Transfer Object for incident data serialization.
# ------------------------------------------------------------

from pydantic import BaseModel, field_validator
from datetime import datetime, timezone
from typing import Optional


class IncidentDTO(BaseModel):

    # Primary key identifier
    id: int

    # Person involved in the incident
    person_id: str

    # Camera that saw it (None = before multi-camera)
    camera_id: Optional[int] = None

    # Incident type (ppe_missing, machine_proximity, zone_violation)
    type: str

    # Severity level (warning, danger, critical)
    severity: str

    # Description text
    description: str

    # Frame where incident was first detected
    frame_id: int

    # Incident lifecycle timestamps
    started_at: datetime
    ended_at: Optional[datetime] = None

    # Duration in seconds
    duration_seconds: Optional[float] = None

    # Whether the incident has been resolved
    resolved: bool

    # Incidents are stored in UTC without a timezone. Mark them as UTC so
    # the JSON says "+00:00" and the browser shows local (Swedish) time.
    @field_validator("started_at", "ended_at")
    @classmethod
    def _as_utc(cls, v):
        if v is not None and v.tzinfo is None:
            return v.replace(tzinfo=timezone.utc)
        return v

    class Config:
        from_attributes = True