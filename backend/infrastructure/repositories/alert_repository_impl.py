# backend/infrastructure/repositories/alert_repository_impl.py

# ------------------------------------------------------------
# ALERT REPOSITORY IMPLEMENTATION
# Performs actual database operations using SQLAlchemy.
# ------------------------------------------------------------

from sqlalchemy.orm import Session
from domain.interfaces.alert_repository import IAlertRepository
from domain.entities.alerts import Alert
from dto.alert_dto import CreateAlertDTO


class AlertRepositoryImpl(IAlertRepository):
    # Initialize repository with a database session
    def __init__(self, db: Session):
        self.db = db

    # Get all alerts
    def get_all_alerts(self):
        return self.db.query(Alert).all()

    # Get alert by ID
    def get_alert(self, alert_id: int):
        return self.db.query(Alert).filter(Alert.id == alert_id).first()

    # Create new alert
    def create_alert(self, data: CreateAlertDTO):
        alert = Alert(
            message=data.message,
            level=data.level,
        )
        self.db.add(alert)
        self.db.commit()
        self.db.refresh(alert)
        return alert

    # Delete alert
    def delete_alert(self, alert_id: int):
        alert = self.get_alert(alert_id)
        if not alert:
            return False
        self.db.delete(alert)
        self.db.commit()
        return True
