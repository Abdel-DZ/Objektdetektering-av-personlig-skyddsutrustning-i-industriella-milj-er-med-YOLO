# backend/api/engine_api.py

# ------------------------------------------------------------
# ENGINE ENDPOINTS
# Handles video upload, processing sessions and analysis results.
# ------------------------------------------------------------

from fastapi import APIRouter, UploadFile, File, HTTPException
from application.services.engine_service import EngineService
from dto.engine_dto import EngineSessionDTO

router = APIRouter(prefix="/engine", tags=["Engine"])


# Upload video for processing
@router.post("/upload", response_model=EngineSessionDTO)
async def upload_video(file: UploadFile = File(...)):
    service = EngineService()
    session = await service.process_video(file)
    return session


# Get session by ID
@router.get("/session/{session_id}", response_model=EngineSessionDTO)
def get_session(session_id: int):
    service = EngineService()
    session = service.get_session(session_id)

    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    return session


# Get latest session
@router.get("/session/latest", response_model=EngineSessionDTO)
def get_latest_session():
    service = EngineService()
    session = service.get_latest_session()
    return session
