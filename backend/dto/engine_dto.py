# backend/dto/engine_dto.py

# ------------------------------------------------------------
# ENGINE SESSION DTO
# Returned to frontend after video processing.
# ------------------------------------------------------------

from pydantic import BaseModel
from datetime import datetime


class EngineSessionDTO(BaseModel):
    id: int
    filename: str
    status: str
    risk_score: float
    ppe_violations: int
    created_at: datetime

    class Config:
        from_attributes = True
