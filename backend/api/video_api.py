# backend/api/video_api.py

# ------------------------------------------------------------
# VIDEO PROCESSING ENDPOINTS
# Handles video upload, frame extraction and AI analysis.
# ------------------------------------------------------------

from fastapi import APIRouter, UploadFile, File, Depends, HTTPException

# Import Services
from application.services.video_service import VideoService
from core.security import get_current_user

# Create API router instance for video endpoints
router = APIRouter(prefix="/video", tags=["Video"])


# Upload video for processing
# Accepts a video file and returns analysis results.
@router.post("/upload")
def upload_video(file: UploadFile = File(...), current_user=Depends(get_current_user)):
    service = VideoService()
    result = service.process_video(file)

    if not result:
        raise HTTPException(status_code=400, detail="Video processing failed")

    return result


# Get processed video session by ID
# Returns stored analysis results.
@router.get("/session/{session_id}")
def get_video_session(session_id: int, current_user=Depends(get_current_user)):
    service = VideoService()
    session = service.get_session(session_id)

    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    return session
