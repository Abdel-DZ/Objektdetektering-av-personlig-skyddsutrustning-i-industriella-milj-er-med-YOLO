# backend/domain/interfaces/engine_repository.py

# ------------------------------------------------------------
# ENGINE REPOSITORY INTERFACE
# Defines DB operations for video processing sessions.
# ------------------------------------------------------------

from domain.entities.engine_session import EngineSession


class IEngineRepository:
    def create_session(self, filename: str, status: str, risk_score: float, ppe_violations: int) -> EngineSession: ...
    def get_session(self, session_id: int) -> EngineSession | None: ...
    def get_latest_session(self) -> EngineSession | None: ...
