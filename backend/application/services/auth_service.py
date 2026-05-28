# backend/application/services/auth_service.py

# ------------------------------------------------------------
# AUTH SERVICE LAYER
# Contains business logic for authentication and token handling.
# ------------------------------------------------------------

from dto.auth_dto import LoginDTO, TokenDTO
from application.validators.auth_validator import AuthValidator
from domain.interfaces.user_repository import IUserRepository
from infrastructure.repositories.user_repository_impl import UserRepositoryImpl
from infrastructure.persistence.db import get_db
from core.security import verify_password, create_access_token


class AuthService:
    # Initialize service with repository and database session
    def __init__(self):
        self.db = next(get_db())
        self.repo: IUserRepository = UserRepositoryImpl(self.db)

    # Login logic
    def login(self, data: LoginDTO):
        AuthValidator.validate_login(data)

        user = self.repo.get_user_by_email(data.email)
        if not user:
            return None

        if not verify_password(data.password, user.password):
            return None

        token = create_access_token({"sub": str(user.id)})
        return TokenDTO(access_token=token)
