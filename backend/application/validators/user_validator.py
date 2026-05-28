# backend/application/validators/user_validator.py

# ------------------------------------------------------------
# USER VALIDATION RULES
# Ensures incoming user data meets required constraints.
# ------------------------------------------------------------

from dto.user_dto import CreateUserDTO, UpdateUserDTO


class UserValidator:
    # Validate data for creating a new user
    @staticmethod
    def validate_create(data: CreateUserDTO):
        if len(data.password) < 6:
            raise ValueError("Password too short")

    # Validate data for updating an existing user
    @staticmethod
    def validate_update(data: UpdateUserDTO):
        if data.password and len(data.password) < 6:
            raise ValueError("Password too short")
