# backend/dto/session_dto.py

# ------------------------------------------------------------
# VIDEO SESSION DATA TRANSFER OBJECTS
# Defines response models for processed video sessions.
# ------------------------------------------------------------

from pydantic import BaseModel


# DTO returned to the client
class SessionDTO(BaseModel):
    id: int
    filename: str
    status: str
    result: dict

    class Config:
        from_attributes = True
