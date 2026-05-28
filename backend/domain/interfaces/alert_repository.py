# backend/domain/interfaces/alert_repository.py

# ------------------------------------------------------------
# ALERT REPOSITORY INTERFACE
# Defines required database operations for alerts.
# ------------------------------------------------------------

from dto.alert_dto import CreateAlertDTO
from domain.entities.alerts import Alert


class IAlertRepository:
    # Return all alerts
    def get_all_alerts(self) -> list[Alert]: ...

    # Return a single alert by ID
    def get_alert(self, alert_id: int) -> Alert | None: ...

    # Create a new alert
    def create_alert(self, data: CreateAlertDTO) -> Alert: ...

    # Delete an alert
    def delete_alert(self, alert_id: int) -> bool: ...
