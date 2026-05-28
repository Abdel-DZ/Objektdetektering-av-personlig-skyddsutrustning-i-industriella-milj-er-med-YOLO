# backend/infrastructure/repositories/event_repository_impl.py

# ------------------------------------------------------------
# EVENT REPOSITORY IMPLEMENTATION
# Performs actual database operations using SQLAlchemy.
# ------------------------------------------------------------

from sqlalchemy.orm import Session
from domain.interfaces.event_repository import IEventRepository
from domain.entities.events import Event


class EventRepositoryImpl(IEventRepository):
    # Initialize repository with a database session
    def __init__(self, db: Session):
        self.db = db

    # Get all events
    def get_all_events(self):
        return self.db.query(Event).order_by(Event.timestamp.desc()).all()

    # Get recent events
    def get_recent_events(self, limit: int):
        return (
            self.db.query(Event)
            .order_by(Event.timestamp.desc())
            .limit(limit)
            .all()
        )

    # Get event by ID
    def get_event(self, event_id: int):
        return self.db.query(Event).filter(Event.id == event_id).first()
