# backend/api/stats_api.py

# ------------------------------------------------------------
# STATS ENDPOINTS
# Provides access to daily statistics and aggregated metrics.
# ------------------------------------------------------------

from fastapi import APIRouter, HTTPException, Depends

# Import Services
from application.services.stats_service import StatsService
from core.security import get_current_user
from dto.stats_dto import StatsDTO

# Create API router instance for stats endpoints
router = APIRouter(prefix="/stats", tags=["Stats"])


# Get all daily stats
# Returns a list of daily statistics.
@router.get("/")
def read_stats(current_user=Depends(get_current_user)):
    service = StatsService()
    return service.get_all_stats()


# Get stats by date
# Returns a single stats record.
@router.get("/{date}", response_model=StatsDTO)
def read_stats_by_date(date: str, current_user=Depends(get_current_user)):
    service = StatsService()
    stats = service.get_stats_by_date(date)

    if not stats:
        raise HTTPException(status_code=404, detail="Stats not found")

    return stats
