# backend/application/services/engine_service.py

# ------------------------------------------------------------
# ENGINE SERVICE
# Handles video processing and session creation.
# ------------------------------------------------------------

import uuid
from datetime import datetime
from dto.engine_dto import EngineSessionDTO
from application.validators.engine_validator import EngineValidator
from domain.interfaces.engine_repository import IEngineRepository
from infrastructure.repositories.engine_repository_impl import EngineRepositoryImpl
from engine.engine import analyze_video  # AI engine hook
from infrastructure.persistence.db import get_db


class EngineService:
    def __init__(self):
        self.db = next(get_db())
        self.repo: IEngineRepository = EngineRepositoryImpl(self.db)

    async def process_video(self, file):
        EngineValidator.validate_video(file.filename)

        # Save file temporarily
        temp_name = f"temp_{uuid.uuid4()}.mp4"
        content = await file.read()
        with open(temp_name, "wb") as f:
            f.write(content)

        # Run AI engine
        result = analyze_video(temp_name)

        # Save session
        session = self.repo.create_session(
            filename=file.filename,
            status="completed",
            risk_score=result["risk_score"],
            ppe_violations=result["ppe_violations"],
        )

        return EngineSessionDTO.from_orm(session)

    def get_session(self, session_id: int):
        session = self.repo.get_session(session_id)
        if not session:
            return None
        return EngineSessionDTO.from_orm(session)

    def get_latest_session(self):
        session = self.repo.get_latest_session()
        if not session:
            return None
        return EngineSessionDTO.from_orm(session)
