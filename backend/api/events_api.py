# backend/api/events_api.py

# ------------------------------------------------------------
# EVENTS ENDPOINTS
# Provides access to system events and recent activity.
# ------------------------------------------------------------

from fastapi import APIRouter, HTTPException, Depends

# Import Services
from application.services.events_service import EventsService
from core.security import get_current_user
from dto.event_dto import EventDTO

# Create API router instance for event endpoints
router = APIRouter(prefix="/events", tags=["Events"])


# Get all events
# Returns a list of all system events.
@router.get("/")
def read_events(current_user=Depends(get_current_user)):
    service = EventsService()
    return service.get_all_events()


# Get recent events
# Returns the most recent events (e.g. last 50).
@router.get("/recent")
def read_recent_events(current_user=Depends(get_current_user)):
    service = EventsService()
    return service.get_recent_events()


# Get event by ID
# Returns a single event object.
@router.get("/{event_id}", response_model=EventDTO)
def read_event(event_id: int, current_user=Depends(get_current_user)):
    service = EventsService()
    event = service.get_event_by_id(event_id)

    if not event:
        raise HTTPException(status_code=404, detail="Event not found")

    return event
