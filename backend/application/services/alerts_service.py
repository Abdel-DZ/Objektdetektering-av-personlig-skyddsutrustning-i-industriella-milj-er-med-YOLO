# backend/application/services/alerts_service.py

# ------------------------------------------------------------
# ALERT SERVICE LAYER
# Contains business logic for alert operations.
# ------------------------------------------------------------

from dto.alert_dto import CreateAlertDTO, AlertDTO
from application.validators.alert_validator import AlertValidator
from domain.interfaces.alert_repository import IAlertRepository
from infrastructure.repositories.alert_repository_impl import AlertRepositoryImpl
from infrastructure.persistence.db import get_db


class AlertsService:
    # Initialize service with repository and database session
    def __init__(self):
        self.db = next(get_db())
        self.repo: IAlertRepository = AlertRepositoryImpl(self.db)

    # Get all alerts
    def get_all_alerts(self):
        alerts = self.repo.get_all_alerts()
        return [AlertDTO.from_orm(a) for a in alerts]

    # Get alert by ID
    def get_alert_by_id(self, alert_id: int):
        alert = self.repo.get_alert(alert_id)
        if not alert:
            return None
        return AlertDTO.from_orm(alert)

    # Create new alert
    def create_alert(self, data: CreateAlertDTO):
        AlertValidator.validate_create(data)
        alert = self.repo.create_alert(data)
        return AlertDTO.from_orm(alert)

    # Delete alert
    def delete_alert(self, alert_id: int):
        return self.repo.delete_alert(alert_id)
