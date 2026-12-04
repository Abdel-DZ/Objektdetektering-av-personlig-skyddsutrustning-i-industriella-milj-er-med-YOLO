# backend/application/services/incident_service.py

# ------------------------------------------------------------
# INCIDENT SERVICE
# Handles incident lifecycle management and cooldown logic.
# ------------------------------------------------------------

import logging
import time
from datetime import datetime, timedelta
from typing import List, Optional, Dict

from domain.interfaces.incident_repository import IIncidentRepository
from infrastructure.repositories.incident_repository_impl import IncidentRepositoryImpl
from infrastructure.repositories.stats_repository_impl import StatsRepositoryImpl
from infrastructure.persistence.db import get_db
from dto.incident_dto import IncidentDTO

logger = logging.getLogger(__name__)

# ------------------------------------------------------------
# IN-MEMORY COOLDOWN TRACKER
# Prevents duplicate incidents for same type within cooldown window
# Key format: "person_id:type", or "camera_id/person_id:type" per camera
# Value: timestamp of last incident creation
# ------------------------------------------------------------
_active_incidents: Dict[str, int] = {}
_cooldown_timestamps: Dict[str, float] = {}
COOLDOWN_SECONDS = 30


def incident_key(person_id, type, camera_id=None) -> str:
    base = f"{person_id}:{type}"
    return base if camera_id is None else f"{camera_id}/{base}"


class IncidentService:
    def __init__(self):
        self.db = next(get_db())
        self.repo: IIncidentRepository = IncidentRepositoryImpl(self.db)
        self.stats_repo = StatsRepositoryImpl(self.db)

    # ------------------------------------------------------------
    # CREATE OR SKIP INCIDENT BASED ON COOLDOWN
    # Returns new incident if created, None if within cooldown window
    # ------------------------------------------------------------
    def handle_incident(self, person_id: str, type: str, severity: str, description: str,
                        frame_id: int, camera_id: Optional[int] = None) -> Optional[IncidentDTO]:
        key = incident_key(person_id, type, camera_id)
        now = time.time()

        # If incident already active in memory — skip DB lookup and return None
        if key in _active_incidents:
            _cooldown_timestamps[key] = now
            return None

        # Check time-based cooldown — skip if within cooldown window
        if key in _cooldown_timestamps:
            elapsed = now - _cooldown_timestamps[key]
            if elapsed < COOLDOWN_SECONDS:
                return None

        # Check if incident already active in database
        existing = self.repo.get_active_incident(person_id, type, camera_id)
        if existing:
            _active_incidents[key] = existing.id
            _cooldown_timestamps[key] = now
            return None

        # Create new incident
        try:
            incident = self.repo.create_incident(
                person_id=person_id,
                type=type,
                severity=severity,
                description=description,
                frame_id=frame_id,
                camera_id=camera_id,
            )
            _active_incidents[key] = incident.id
            _cooldown_timestamps[key] = now
            logger.info(f"New incident created: {key} (id={incident.id})")
            return IncidentDTO.model_validate(incident)

        except Exception as e:
            logger.error(f"Failed to create incident: {e}")
            return None

    # ------------------------------------------------------------
    # RESOLVE INCIDENT WHEN PERSON IS COMPLIANT AGAIN
    # Creates an info incident to mark compliance restored
    # ------------------------------------------------------------
    def resolve_incident(self, person_id: str, type: str,
                         camera_id: Optional[int] = None) -> Optional[IncidentDTO]:
        key = incident_key(person_id, type, camera_id)

        if key not in _active_incidents:
            return None

        incident_id = _active_incidents.pop(key)

        try:
            incident = self.repo.resolve_incident(incident_id)
            if incident:
                logger.info(f"Incident resolved: {key} (id={incident_id})")
                return IncidentDTO.model_validate(incident)

        except Exception as e:
            logger.error(f"Failed to resolve incident: {e}")

        return None

    # Get all incidents
    def get_all_incidents(self) -> List[IncidentDTO]:
        incidents = self.repo.get_all_incidents()
        return [IncidentDTO.model_validate(i) for i in incidents]

    # Get incidents by date range
    def get_incidents_by_date(self, start_date, end_date) -> List[IncidentDTO]:
        incidents = self.repo.get_incidents_by_date(start_date, end_date)
        return [IncidentDTO.model_validate(i) for i in incidents]

    # Get incidents by severity
    def get_incidents_by_severity(self, severity: str) -> List[IncidentDTO]:
        incidents = self.repo.get_incidents_by_severity(severity)
        return [IncidentDTO.model_validate(i) for i in incidents]

    # ------------------------------------------------------------
    # GET AGGREGATED STATS FOR LAST 7 DAYS
    # Returns per-day breakdown and weekly summary for dashboard
    # Includes safety_pct per day from stats_daily frame counts
    # ------------------------------------------------------------
    def get_stats(self, camera_id: Optional[int] = None) -> Dict:
        """Last 7 days; camera_id = only that camera."""
        today = datetime.utcnow().date()
        week_start = today - timedelta(days=6)

        incidents = self.repo.get_incidents_by_date(
            datetime.combine(week_start, datetime.min.time()),
            datetime.combine(today, datetime.max.time())
        )

        # Build per-day stats
        days_map: Dict[str, Dict] = {}
        for i in range(7):
            day = (week_start + timedelta(days=i)).isoformat()
            days_map[day] = {
                "date": day,
                "total_incidents": 0,
                "infos": 0,
                "warnings": 0,
                "dangers": 0,
                "criticals": 0,
                "ppe_violations": 0,
                "safety_pct": None,     # None = no camera ran that day
            }

        if camera_id is not None:
            incidents = [i for i in incidents if i.camera_id == camera_id]

        for incident in incidents:
            day = incident.started_at.date().isoformat()
            if day not in days_map:
                continue

            days_map[day]["total_incidents"] += 1

            # Count by severity
            if incident.severity == "info":
                days_map[day]["infos"] += 1
            elif incident.severity == "warning":
                days_map[day]["warnings"] += 1
            elif incident.severity == "danger":
                days_map[day]["dangers"] += 1
            elif incident.severity == "critical":
                days_map[day]["criticals"] += 1

            # Count ppe_missing by type
            if incident.type == "ppe_missing":
                days_map[day]["ppe_violations"] += 1

        # ------------------------------------------------------------
        # ENRICH WITH FRAME COUNTS FROM STATS_DAILY
        # Calculate safety_pct = compliant_frames / total_frames * 100
        # ------------------------------------------------------------
        for day in days_map:
            try:
                record = (self.stats_repo.get_camera_stats(day, camera_id)
                          if camera_id is not None
                          else self.stats_repo.get_stats_by_date(day))
                if record and record.total_frames and record.total_frames > 0:
                    days_map[day]["safety_pct"] = round(
                        (record.compliant_frames or 0) / record.total_frames * 100, 1
                    )
            except Exception as e:
                logger.error(f"Failed to get frame counts for {day}: {e}")

        days = list(days_map.values())

        # Summary
        total = sum(d["total_incidents"] for d in days)
        worst_day = max(days, key=lambda d: d["total_incidents"])["date"] if total > 0 else None
        best_day = min(days, key=lambda d: d["total_incidents"])["date"] if total > 0 else None

        return {
            "week_number": today.isocalendar()[1],
            "days": days,
            "summary": {
                "total": total,
                "worst_day": worst_day,
                "best_day": best_day,
                "avg_per_day": round(total / 7, 1),
            }
        }