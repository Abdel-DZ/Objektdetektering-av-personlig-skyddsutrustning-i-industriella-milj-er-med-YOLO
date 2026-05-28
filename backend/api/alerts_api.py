# backend/api/alerts_api.py

# ------------------------------------------------------------
# ALERT MANAGEMENT ENDPOINTS
# Handles creation, retrieval and deletion of alerts.
# ------------------------------------------------------------

from fastapi import APIRouter, HTTPException, Depends

# Import Services
from application.services.alerts_service import AlertsService
from core.security import get_current_user
from dto.alert_dto import AlertDTO, CreateAlertDTO

# Create API router instance for alert endpoints
router = APIRouter(prefix="/alerts", tags=["Alerts"])


# Get all alerts
# Returns a list of all alerts.
@router.get("/")
def read_alerts(current_user=Depends(get_current_user)):
    service = AlertsService()
    return service.get_all_alerts()


# Get alert by ID
# Returns a single alert object.
@router.get("/{alert_id}", response_model=AlertDTO)
def read_alert(alert_id: int, current_user=Depends(get_current_user)):
    service = AlertsService()
    alert = service.get_alert_by_id(alert_id)

    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")

    return alert


# Create new alert
# Creates a new alert in the system.
@router.post("/", response_model=AlertDTO)
def create_alert(data: CreateAlertDTO, current_user=Depends(get_current_user)):
    service = AlertsService()
    return service.create_alert(data)


# Delete alert
# Removes an alert from the system.
@router.delete("/{alert_id}")
def delete_alert(alert_id: int, current_user=Depends(get_current_user)):
    service = AlertsService()
    return service.delete_alert(alert_id)
