# backend/domain/interfaces/session_repository.py

# ------------------------------------------------------------
# SESSION REPOSITORY INTERFACE
# Defines required database operations for video sessions.
# ------------------------------------------------------------

from domain.entities.sessions import Session


class ISessionRepository:
    # Create a new session
    def create_session(self, filename: str, result: dict) -> Session: ...

    # Get a session by ID
    def get_session(self, session_id: int) -> Session | None: ...
