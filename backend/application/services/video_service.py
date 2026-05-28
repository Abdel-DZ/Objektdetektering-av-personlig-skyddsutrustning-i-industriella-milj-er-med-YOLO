# backend/application/services/video_service.py

# ------------------------------------------------------------
# VIDEO SERVICE LAYER
# Contains business logic for video processing and session storage.
# ------------------------------------------------------------

from application.validators.video_validator import VideoValidator
from domain.interfaces.session_repository import ISessionRepository
from infrastructure.repositories.session_repository_impl import SessionRepositoryImpl
from infrastructure.persistence.db import get_db
from dto.session_dto import SessionDTO

from engine.engine import process_video_file


class VideoService:
    def __init__(self):
        self.db = next(get_db())
        self.repo: ISessionRepository = SessionRepositoryImpl(self.db)

    def process_video(self, file):
        VideoValidator.validate_file(file.filename)
        result = process_video_file(file.file)
        session = self.repo.create_session(file.filename, result)
        return SessionDTO.from_orm(session)

    def get_session(self, session_id: int):
        session = self.repo.get_session(session_id)
        if not session:
            return None
        return SessionDTO.from_orm(session)
