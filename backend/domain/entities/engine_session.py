# backend/domain/entities/engine_session.py

# ------------------------------------------------------------
# ENGINE SESSION MODEL
# Stores results of processed videos.
# ------------------------------------------------------------

from sqlalchemy import Column, Integer, String, Float, DateTime
from datetime import datetime
from infrastructure.persistence.db import Base


class EngineSession(Base):
    __tablename__ = "engine_sessions"

    id = Column(Integer, primary_key=True, index=True)
    filename = Column(String)
    status = Column(String)
    risk_score = Column(Float)
    ppe_violations = Column(Integer)
    created_at = Column(DateTime, default=datetime.utcnow)
