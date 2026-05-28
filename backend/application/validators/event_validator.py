# backend/application/validators/event_validator.py

# ------------------------------------------------------------
# EVENT VALIDATION RULES
# Ensures event data meets required constraints (if created manually).
# ------------------------------------------------------------

from dto.event_dto import EventDTO


class EventValidator:
    # Example validation (extend if you add manual creation)
    @staticmethod
    def validate_event(data: EventDTO):
        if not data.type:
            raise ValueError("Event type is required")
        if not data.description:
            raise ValueError("Event description is required")
