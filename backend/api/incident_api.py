# backend/api/incident_api.py

# ------------------------------------------------------------
# INCIDENT ENDPOINTS
# Provides REST API for incident data access and management.
# ------------------------------------------------------------

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from datetime import datetime
from application.services.incident_service import IncidentService
from core.security import get_current_user

router = APIRouter(
    prefix="/incidents",
    tags=["Incidents"],
    dependencies=[Depends(get_current_user)],  # every endpoint requires login
)


# Get all incidents
@router.get("/")
def get_all_incidents():
    try:
        service = IncidentService()
        return service.get_all_incidents()
    except Exception as e:
        return JSONResponse(status_code=500, content={"error": str(e)})


# Get incidents by severity
@router.get("/severity/{severity}")
def get_incidents_by_severity(severity: str):
    try:
        service = IncidentService()
        return service.get_incidents_by_severity(severity)
    except Exception as e:
        return JSONResponse(status_code=500, content={"error": str(e)})


# Get incidents by date range
@router.get("/range")
def get_incidents_by_date(start: datetime, end: datetime):
    try:
        service = IncidentService()
        return service.get_incidents_by_date(start, end)
    except Exception as e:
        return JSONResponse(status_code=500, content={"error": str(e)})


# ------------------------------------------------------------
# GET AGGREGATED STATS FOR LAST 7 DAYS
# Used by dashboard for charts and KPI cards
# ------------------------------------------------------------
@router.get("/stats")
def get_incident_stats():
    try:
        service = IncidentService()
        return service.get_stats()
    except Exception as e:
        return JSONResponse(status_code=500, content={"error": str(e)})