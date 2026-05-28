# backend/application/validators/alert_validator.py

# ------------------------------------------------------------
# ALERT VALIDATION RULES
# Ensures incoming alert data meets required constraints.
# ------------------------------------------------------------

from dto.alert_dto import CreateAlertDTO


class AlertValidator:
    # Validate data for creating a new alert
    @staticmethod
    def validate_create(data: CreateAlertDTO):
        if not data.message:
            raise ValueError("Alert message is required")
        if data.level not in ["info", "warning", "critical"]:
            raise ValueError("Invalid alert level")
