# backend/dto/incident_dto.py

# ------------------------------------------------------------
# INCIDENT DTO
# Data Transfer Object for incident data serialization.
# ------------------------------------------------------------

from pydantic import BaseModel
from datetime import datetime
from typing import Optional


class IncidentDTO(BaseModel):

    # Primary key identifier
    id: int

    # Person involved in the incident
    person_id: str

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

    class Config:
        from_attributes = True