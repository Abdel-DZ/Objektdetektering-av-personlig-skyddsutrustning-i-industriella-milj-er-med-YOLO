# backend/infrastructure/repositories/session_repository_impl.py

# ------------------------------------------------------------
# SESSION REPOSITORY IMPLEMENTATION
# Performs actual database operations using SQLAlchemy.
# ------------------------------------------------------------

from sqlalchemy.orm import Session as DBSession
from domain.interfaces.session_repository import ISessionRepository
from domain.entities.sessions import Session


class SessionRepositoryImpl(ISessionRepository):
    # Initialize repository with a database session
    def __init__(self, db: DBSession):
        self.db = db

    # Create new session
    def create_session(self, filename: str, result: dict):
        session = Session(
            filename=filename,
            status="completed",
            result=result,
        )
        self.db.add(session)
        self.db.commit()
        self.db.refresh(session)
        return session

    # Get session by ID
    def get_session(self, session_id: int):
        return self.db.query(Session).filter(Session.id == session_id).first()
