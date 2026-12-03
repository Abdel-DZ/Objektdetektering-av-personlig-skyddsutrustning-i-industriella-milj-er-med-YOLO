# backend/application/validators/user_validator.py

# ------------------------------------------------------------
# USER VALIDATION RULES
# Ensures incoming user data meets required constraints.
# ------------------------------------------------------------

from dto.user_dto import CreateUserDTO, UpdateUserDTO


VALID_ROLES = {"admin", "manager", "operator"}


class UserValidator:
    # Validate data for creating a new user
    @staticmethod
    def validate_create(data: CreateUserDTO):
        if len(data.password) < 6:
            raise ValueError("Password too short")
        if data.role not in VALID_ROLES:
            raise ValueError(f"Invalid role, use one of: {sorted(VALID_ROLES)}")

    # Validate data for updating an existing user
    @staticmethod
    def validate_update(data: UpdateUserDTO):
        if data.password and len(data.password) < 6:
            raise ValueError("Password too short")
        if data.role and data.role not in VALID_ROLES:
            raise ValueError(f"Invalid role, use one of: {sorted(VALID_ROLES)}")
