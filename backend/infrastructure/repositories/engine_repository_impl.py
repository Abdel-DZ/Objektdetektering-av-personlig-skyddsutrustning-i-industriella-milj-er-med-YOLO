# backend/infrastructure/repositories/engine_repository_impl.py

# ------------------------------------------------------------
# ENGINE REPOSITORY IMPLEMENTATION
# Performs DB operations for engine sessions.
# ------------------------------------------------------------

from sqlalchemy.orm import Session
from domain.interfaces.engine_repository import IEngineRepository
from domain.entities.engine_session import EngineSession


class EngineRepositoryImpl(IEngineRepository):
    def __init__(self, db: Session):
        self.db = db

    def create_session(self, filename, status, risk_score, ppe_violations):
        session = EngineSession(
            filename=filename,
            status=status,
            risk_score=risk_score,
            ppe_violations=ppe_violations,
        )
        self.db.add(session)
        self.db.commit()
        self.db.refresh(session)
        return session

    def get_session(self, session_id):
        return self.db.query(EngineSession).filter(EngineSession.id == session_id).first()

    def get_latest_session(self):
        return (
            self.db.query(EngineSession)
            .order_by(EngineSession.created_at.desc())
            .first()
        )
