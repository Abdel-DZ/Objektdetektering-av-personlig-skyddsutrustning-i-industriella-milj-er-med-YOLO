# backend/domain/interfaces/user_repository.py

# ------------------------------------------------------------
# USER REPOSITORY INTERFACE
# Defines required database operations for users.
# ------------------------------------------------------------

from dto.user_dto import CreateUserDTO, UpdateUserDTO
from domain.entities.users import User


class IUserRepository:
    # Return all users
    def get_all_users(self) -> list[User]: ...

    # Return a single user by ID
    def get_user(self, user_id: int) -> User | None: ...

    # Return a user by email (used for login)
    def get_user_by_email(self, email: str) -> User | None: ...

    # Create a new user
    def create_user(self, data: CreateUserDTO) -> User: ...

    # Update an existing user
    def update_user(self, user_id: int, data: UpdateUserDTO) -> User: ...

    # Delete a user
    def delete_user(self, user_id: int) -> bool: ...
