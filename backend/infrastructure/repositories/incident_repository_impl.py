# backend/infrastructure/repositories/incident_repository_impl.py

# ------------------------------------------------------------
# INCIDENT REPOSITORY IMPLEMENTATION
# Performs actual database operations using SQLAlchemy.
# ------------------------------------------------------------

from sqlalchemy.orm import Session
from datetime import datetime
from typing import List, Optional

from domain.interfaces.incident_repository import IIncidentRepository
from domain.entities.incident import Incident


class IncidentRepositoryImpl(IIncidentRepository):

    # Initialize repository with a database session
    def __init__(self, db: Session):
        self.db = db

    # Create a new incident
    def create_incident(self, person_id: str, type: str, severity: str, description: str,
                        frame_id: int, camera_id: Optional[int] = None) -> Incident:
        incident = Incident(
            person_id=person_id,
            camera_id=camera_id,
            type=type,
            severity=severity,
            description=description,
            frame_id=frame_id,
            started_at=datetime.utcnow(),
            resolved=False
        )
        self.db.add(incident)
        self.db.commit()
        self.db.refresh(incident)
        return incident

    # Resolve an existing incident
    def resolve_incident(self, incident_id: int) -> Optional[Incident]:
        incident = self.db.query(Incident).filter(Incident.id == incident_id).first()
        if not incident:
            return None

        incident.ended_at = datetime.utcnow()
        incident.resolved = True
        incident.duration_seconds = (
            incident.ended_at - incident.started_at
        ).total_seconds()

        self.db.commit()
        self.db.refresh(incident)
        return incident

    # Get active (unresolved) incident by person and type
    def get_active_incident(self, person_id: str, type: str,
                            camera_id: Optional[int] = None) -> Optional[Incident]:
        return (
            self.db.query(Incident)
            .filter(
                Incident.person_id == person_id,
                Incident.type == type,
                Incident.camera_id == camera_id if camera_id is not None
                else Incident.camera_id.is_(None),
                Incident.resolved == False
            )
            .first()
        )

    # Get all incidents
    def get_all_incidents(self) -> List[Incident]:
        return self.db.query(Incident).order_by(Incident.started_at.desc()).all()

    # Get incidents by date range
    def get_incidents_by_date(self, start_date, end_date) -> List[Incident]:
        return (
            self.db.query(Incident)
            .filter(
                Incident.started_at >= start_date,
                Incident.started_at <= end_date
            )
            .order_by(Incident.started_at.desc())
            .all()
        )

    # Get incidents by severity
    def get_incidents_by_severity(self, severity: str) -> List[Incident]:
        return (
            self.db.query(Incident)
            .filter(Incident.severity == severity)
            .order_by(Incident.started_at.desc())
            .all()
        )