# backend/dto/event_dto.py

# ------------------------------------------------------------
# EVENT DATA TRANSFER OBJECTS
# Defines response models for system events.
# ------------------------------------------------------------

from pydantic import BaseModel
from datetime import datetime


# DTO returned to the client
class EventDTO(BaseModel):
    id: int
    type: str
    user_id: int | None
    description: str
    timestamp: datetime

    class Config:
        from_attributes = True
