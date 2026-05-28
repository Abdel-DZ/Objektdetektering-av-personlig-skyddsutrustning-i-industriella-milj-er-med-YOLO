# backend/domain/entities/session.py

# ------------------------------------------------------------
# VIDEO SESSION DATABASE MODEL
# SQLAlchemy ORM mapping for processed video sessions.
# ------------------------------------------------------------

from sqlalchemy import Column, Integer, String, JSON
from infrastructure.persistence.db import Base


class Session(Base):
    __tablename__ = "sessions"

    # Primary key identifier
    id = Column(Integer, primary_key=True, index=True)

    # Original filename
    filename = Column(String)

    # Processing status
    status = Column(String)

    # AI analysis result (JSON)
    result = Column(JSON)
