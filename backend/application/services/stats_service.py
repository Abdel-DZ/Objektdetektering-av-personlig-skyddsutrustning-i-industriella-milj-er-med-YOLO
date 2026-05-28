# backend/application/services/stats_service.py

# ------------------------------------------------------------
# STATS SERVICE LAYER
# Contains business logic for statistics operations.
# ------------------------------------------------------------

from dto.stats_dto import StatsDTO
from application.validators.stats_validator import StatsValidator
from domain.interfaces.stats_repository import IStatsRepository
from infrastructure.repositories.stats_repository_impl import StatsRepositoryImpl
from infrastructure.persistence.db import get_db


class StatsService:
    # Initialize service with repository and database session
    def __init__(self):
        self.db = next(get_db())
        self.repo: IStatsRepository = StatsRepositoryImpl(self.db)

    # Get all stats
    def get_all_stats(self):
        stats = self.repo.get_all_stats()
        return [StatsDTO.from_orm(s) for s in stats]

    # Get stats by date
    def get_stats_by_date(self, date: str):
        StatsValidator.validate_date(date)
        stats = self.repo.get_stats_by_date(date)
        if not stats:
            return None
        return StatsDTO.from_orm(stats)
