# backend/dto/alert_dto.py

# ------------------------------------------------------------
# ALERT DATA TRANSFER OBJECTS
# Defines request and response models for alert operations.
# ------------------------------------------------------------

from pydantic import BaseModel


# DTO used when creating a new alert
class CreateAlertDTO(BaseModel):
    message: str
    level: str   # e.g. "info", "warning", "critical"


# DTO returned to the client
class AlertDTO(BaseModel):
    id: int
    message: str
    level: str

    class Config:
        from_attributes = True
