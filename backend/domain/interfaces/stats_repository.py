# backend/domain/interfaces/stats_repository.py

# ------------------------------------------------------------
# STATS REPOSITORY INTERFACE
# Defines required database operations for statistics.
# ------------------------------------------------------------

from domain.entities.stats_daily import StatsDaily


class IStatsRepository:
    # Return all stats
    def get_all_stats(self) -> list[StatsDaily]: ...

    # Return stats for a specific date
    def get_stats_by_date(self, date: str) -> StatsDaily | None: ...
