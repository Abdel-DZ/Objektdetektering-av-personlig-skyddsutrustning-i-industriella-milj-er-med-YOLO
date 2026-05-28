# backend/domain/interfaces/event_repository.py

# ------------------------------------------------------------
# EVENT REPOSITORY INTERFACE
# Defines required database operations for events.
# ------------------------------------------------------------

from domain.entities.events import Event


class IEventRepository:
    # Return all events
    def get_all_events(self) -> list[Event]: ...

    # Return recent events
    def get_recent_events(self, limit: int) -> list[Event]: ...

    # Return a single event by ID
    def get_event(self, event_id: int) -> Event | None: ...
