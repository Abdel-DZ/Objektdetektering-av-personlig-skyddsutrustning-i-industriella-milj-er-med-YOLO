# backend/infrastructure/repositories/stats_repository_impl.py

# ------------------------------------------------------------
# STATS REPOSITORY IMPLEMENTATION
# Performs actual database operations using SQLAlchemy.
# ------------------------------------------------------------

from sqlalchemy.orm import Session
from domain.interfaces.stats_repository import IStatsRepository
from domain.entities.stats_daily import CameraStatsDaily, StatsDaily


class StatsRepositoryImpl(IStatsRepository):
    # Initialize repository with a database session
    def __init__(self, db: Session):
        self.db = db

    # Get all stats
    def get_all_stats(self):
        return self.db.query(StatsDaily).all()

    # Get stats by date
    def get_stats_by_date(self, date: str):
        return self.db.query(StatsDaily).filter(StatsDaily.date == date).first()

    # ------------------------------------------------------------
    # UPDATE DAILY FRAME COUNTS
    # Increments total_frames and optionally compliant_frames for a given date
    # ------------------------------------------------------------
    def update_frame_counts(self, date: str, is_compliant: bool, count: int = 1):
        """Add `count` frames (of which all compliant if is_compliant)."""
        record = self.db.query(StatsDaily).filter(StatsDaily.date == date).first()

        if not record:
            record = StatsDaily(
                date=date,
                total_alerts=0,
                critical_alerts=0,
                warnings=0,
                total_frames=0,
                compliant_frames=0,
            )
            self.db.add(record)

        record.total_frames = (record.total_frames or 0) + count
        if is_compliant:
            record.compliant_frames = (record.compliant_frames or 0) + count

        self.db.commit()

    # ------------------------------------------------------------
    # PER CAMERA
    # ------------------------------------------------------------
    def add_camera_frames(self, date: str, camera_id: int, total: int, compliant: int):
        row = (self.db.query(CameraStatsDaily)
               .filter(CameraStatsDaily.date == date, CameraStatsDaily.camera_id == camera_id)
               .first())
        if row is None:
            row = CameraStatsDaily(date=date, camera_id=camera_id,
                                   total_frames=0, compliant_frames=0)
            self.db.add(row)
        row.total_frames = (row.total_frames or 0) + total
        row.compliant_frames = (row.compliant_frames or 0) + compliant
        self.db.commit()

    def get_camera_stats(self, date: str, camera_id: int):
        return (self.db.query(CameraStatsDaily)
                .filter(CameraStatsDaily.date == date, CameraStatsDaily.camera_id == camera_id)
                .first())
