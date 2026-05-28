# backend/application/services/users_service.py

# ------------------------------------------------------------
# USER SERVICE LAYER
# Contains business logic for user operations.
# ------------------------------------------------------------

from dto.user_dto import CreateUserDTO, UpdateUserDTO, UserDTO
from application.validators.user_validator import UserValidator
from domain.interfaces.user_repository import IUserRepository
from infrastructure.repositories.user_repository_impl import UserRepositoryImpl
from infrastructure.persistence.db import get_db


class UsersService:
    # Initialize service with repository and database session
    def __init__(self):
        self.db = next(get_db())
        self.repo: IUserRepository = UserRepositoryImpl(self.db)

    # Get all users from the repository
    def get_all_users(self):
        users = self.repo.get_all_users()
        return [UserDTO.from_orm(u) for u in users]

    # Get a single user by ID
    def get_user_by_id(self, user_id: int):
        user = self.repo.get_user(user_id)
        if not user:
            return None
        return UserDTO.from_orm(user)

    # Create a new user
    def create_user(self, data: CreateUserDTO):
        UserValidator.validate_create(data)
        user = self.repo.create_user(data)
        return UserDTO.from_orm(user)

    # Update an existing user
    def update_user(self, user_id: int, data: UpdateUserDTO):
        UserValidator.validate_update(data)
        user = self.repo.update_user(user_id, data)
        return UserDTO.from_orm(user)

    # Delete a user
    def delete_user(self, user_id: int):
        return self.repo.delete_user(user_id)
