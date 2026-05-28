# backend/application/services/events_service.py

# ------------------------------------------------------------
# EVENTS SERVICE LAYER
# Contains business logic for event retrieval and summaries.
# ------------------------------------------------------------

from dto.event_dto import EventDTO
from domain.interfaces.event_repository import IEventRepository
from infrastructure.repositories.event_repository_impl import EventRepositoryImpl
from infrastructure.persistence.db import get_db


class EventsService:
    # Initialize service with repository and database session
    def __init__(self):
        self.db = next(get_db())
        self.repo: IEventRepository = EventRepositoryImpl(self.db)

    # Get all events
    def get_all_events(self):
        events = self.repo.get_all_events()
        return [EventDTO.from_orm(e) for e in events]

    # Get recent events (e.g. last 50)
    def get_recent_events(self, limit: int = 50):
        events = self.repo.get_recent_events(limit)
        return [EventDTO.from_orm(e) for e in events]

    # Get event by ID
    def get_event_by_id(self, event_id: int):
        event = self.repo.get_event(event_id)
        if not event:
            return None
        return EventDTO.from_orm(event)
