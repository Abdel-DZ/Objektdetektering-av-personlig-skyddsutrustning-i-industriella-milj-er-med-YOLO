# backend/domain/entities/alert.py

# ------------------------------------------------------------
# ALERT DATABASE MODEL
# SQLAlchemy ORM mapping for the alerts table.
# ------------------------------------------------------------

from sqlalchemy import Column, Integer, String
from infrastructure.persistence.db import Base


class Alert(Base):
    __tablename__ = "alerts"

    # Primary key identifier
    id = Column(Integer, primary_key=True, index=True)

    # Alert message text
    message = Column(String)

    # Alert severity level
    level = Column(String)
