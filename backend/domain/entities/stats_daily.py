# backend/domain/entities/stats_daily.py

# ------------------------------------------------------------
# DAILY STATS DATABASE MODEL
# SQLAlchemy ORM mapping for daily statistics.
# ------------------------------------------------------------

from sqlalchemy import Column, Integer, String, UniqueConstraint
from infrastructure.persistence.db import Base


class StatsDaily(Base):
    __tablename__ = "stats_daily"

    # Primary key identifier
    id = Column(Integer, primary_key=True, index=True)

    # Date of the stats (YYYY-MM-DD)
    date = Column(String, unique=True, index=True)

    # Total number of alerts
    total_alerts = Column(Integer)

    # Number of critical alerts
    critical_alerts = Column(Integer)

    # Number of warnings
    warnings = Column(Integer)

    # Total frames processed per day
    total_frames = Column(Integer, default=0)

    # Frames without any violation — used for Safety % calculation
    compliant_frames = Column(Integer, default=0)


class CameraStatsDaily(Base):
    """Frame counts per camera and day (Safety % per camera)."""
    __tablename__ = "camera_stats_daily"
    __table_args__ = (UniqueConstraint("date", "camera_id"),)

    id = Column(Integer, primary_key=True)
    date = Column(String, index=True)
    camera_id = Column(Integer, index=True)
    total_frames = Column(Integer, default=0)
    compliant_frames = Column(Integer, default=0)
