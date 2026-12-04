# backend/domain/interfaces/incident_repository.py

# ------------------------------------------------------------
# INCIDENT REPOSITORY INTERFACE
# Defines the contract for incident data access operations.
# ------------------------------------------------------------

from abc import ABC, abstractmethod
from typing import List, Optional
from domain.entities.incident import Incident


class IIncidentRepository(ABC):

    # Create a new incident
    @abstractmethod
    def create_incident(self, person_id: str, type: str, severity: str, description: str,
                        frame_id: int, camera_id: Optional[int] = None) -> Incident:
        pass

    # Resolve an existing incident
    @abstractmethod
    def resolve_incident(self, incident_id: int) -> Optional[Incident]:
        pass

    # Get active (unresolved) incident by person and type
    @abstractmethod
    def get_active_incident(self, person_id: str, type: str,
                            camera_id: Optional[int] = None) -> Optional[Incident]:
        pass

    # Get all incidents
    @abstractmethod
    def get_all_incidents(self) -> List[Incident]:
        pass

    # Get incidents by date range
    @abstractmethod
    def get_incidents_by_date(self, start_date, end_date) -> List[Incident]:
        pass

    # Get incidents by severity
    @abstractmethod
    def get_incidents_by_severity(self, severity: str) -> List[Incident]:
        pass