# backend/infrastructure/repositories/user_repository_impl.py

# ------------------------------------------------------------
# USER REPOSITORY IMPLEMENTATION
# Performs actual database operations using SQLAlchemy.
# ------------------------------------------------------------

from sqlalchemy.orm import Session
from domain.interfaces.user_repository import IUserRepository
from domain.entities.users import User
from dto.user_dto import CreateUserDTO, UpdateUserDTO


class UserRepositoryImpl(IUserRepository):
    # Initialize repository with a database session
    def __init__(self, db: Session):
        self.db = db

    # Get all users from the database
    def get_all_users(self):
        return self.db.query(User).all()

    # Get a single user by ID
    def get_user(self, user_id: int):
        return self.db.query(User).filter(User.id == user_id).first()

    # Get user by email
    def get_user_by_email(self, email: str):
        return self.db.query(User).filter(User.email == email).first()

    # Create a new user record
    def create_user(self, data: CreateUserDTO):
        from core.security import hash_password  # local import avoids circular import

        user = User(
            email=data.email,
            password=hash_password(data.password),
            full_name=data.full_name,
            role=data.role,
        )
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        return user

    # Update an existing user record
    def update_user(self, user_id: int, data: UpdateUserDTO):
        from core.security import hash_password  # local import avoids circular import

        user = self.get_user(user_id)
        if not user:
            return None
        if data.full_name:
            user.full_name = data.full_name
        if data.password:
            user.password = hash_password(data.password)
        if data.role:
            user.role = data.role
        self.db.commit()
        self.db.refresh(user)
        return user

    # Delete a user record
    def delete_user(self, user_id: int):
        user = self.get_user(user_id)
        if not user:
            return False
        self.db.delete(user)
        self.db.commit()
        return True
