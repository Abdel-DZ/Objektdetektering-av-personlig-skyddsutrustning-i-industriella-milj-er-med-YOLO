# backend/application/validators/auth_validator.py

# ------------------------------------------------------------
# AUTH VALIDATION RULES
# Ensures login data meets required constraints.
# ------------------------------------------------------------

from dto.auth_dto import LoginDTO


class AuthValidator:
    # Validate login request
    @staticmethod
    def validate_login(data: LoginDTO):
        if not data.email or not data.password:
            raise ValueError("Email and password are required")
