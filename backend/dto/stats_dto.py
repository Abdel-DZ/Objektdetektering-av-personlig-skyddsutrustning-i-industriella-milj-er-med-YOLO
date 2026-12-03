# backend/dto/stats_dto.py

# ------------------------------------------------------------
# STATS DATA TRANSFER OBJECTS
# Defines request and response models for statistics.
# ------------------------------------------------------------

from pydantic import BaseModel


# DTO returned to the client
class StatsDTO(BaseModel):
    id: int
    date: str
    total_alerts: int
    critical_alerts: int
    warnings: int

    class Config:
        from_attributes = True
