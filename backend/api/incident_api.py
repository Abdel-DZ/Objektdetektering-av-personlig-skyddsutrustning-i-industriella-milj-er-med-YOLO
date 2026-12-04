# backend/api/incident_api.py

# ------------------------------------------------------------
# INCIDENT ENDPOINTS
# Provides REST API for incident data access and management.
# ------------------------------------------------------------

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from datetime import datetime
from typing import Optional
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
# PER-PERSON LOG FOR ONE DAY
# "Person 7 without helmet 07:42-09:15". Day defaults to today (local).
# ------------------------------------------------------------
@router.get("/persons")
def get_person_log(day: Optional[str] = None):
    try:
        from infrastructure.persistence.db import get_db
        from infrastructure.repositories.person_compliance_repository_impl import (
            PersonComplianceRepository)
        day = day or datetime.now().date().isoformat()
        db = next(get_db())
        try:
            rows = PersonComplianceRepository(db).get_day(day)
        finally:
            db.close()

        from infrastructure.repositories.camera_repository_impl import CameraRepository
        db = next(get_db())
        try:
            names = {c.id: c.name for c in CameraRepository(db).list()}
        finally:
            db.close()

        # Person numbers are per camera: group by (camera, person)
        persons = {}
        for r in rows:
            seconds = (r.ended_at - r.started_at).total_seconds() if r.ended_at else None
            persons.setdefault((r.camera_id, r.person_id), []).append({
                "missing": [m for m in (r.missing or "").split(",") if m],
                "started_at": r.started_at.isoformat() if r.started_at else None,
                "ended_at": r.ended_at.isoformat() if r.ended_at else None,
                "ended_by": r.ended_by,          # None = still open
                "ai_verdict": r.ai_verdict,      # None = not reviewed
                "ai_reason": r.ai_reason,
                "notify_status": r.notify_status,   # None = no notification
                "notify_detail": r.notify_detail,
                "duration_seconds": seconds,
            })
        return {
            "day": day,
            "persons": [{"person_id": pid, "camera_id": cam,
                         "camera_name": names.get(cam, "Borttagen kamera" if cam else ""),
                         "periods": periods}
                        for (cam, pid), periods in sorted(persons.items(),
                                                          key=lambda kv: (kv[0][0] or 0, kv[0][1]))],
        }
    except Exception as e:
        return JSONResponse(status_code=500, content={"error": str(e)})


# ------------------------------------------------------------
# LONG-TERM TREND: one row per month (anonymous totals, see
# engine/retention.py), e.g. is the number of people without PPE going down?
# ------------------------------------------------------------
@router.get("/trend")
def get_trend(months: int = 12, camera_id: Optional[int] = None):
    try:
        from infrastructure.persistence.db import get_db
        from engine.retention import trend
        months = max(1, min(60, months))
        db = next(get_db())
        try:
            return {"months": trend(db, months, camera_id)}
        finally:
            db.close()
    except Exception as e:
        return JSONResponse(status_code=500, content={"error": str(e)})


# ------------------------------------------------------------
# GET AGGREGATED STATS FOR LAST 7 DAYS
# Used by dashboard for charts and KPI cards
# ------------------------------------------------------------
@router.get("/stats")
def get_incident_stats(camera_id: Optional[int] = None):
    try:
        service = IncidentService()
        return service.get_stats(camera_id)
    except Exception as e:
        return JSONResponse(status_code=500, content={"error": str(e)})