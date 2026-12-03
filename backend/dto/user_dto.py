# backend/dto/user_dto.py

# ------------------------------------------------------------
# USER DATA TRANSFER OBJECTS
# Defines request and response models for user operations.
# ------------------------------------------------------------

from pydantic import BaseModel, EmailStr


# DTO used when creating a new user
class CreateUserDTO(BaseModel):
    email: EmailStr
    password: str
    full_name: str
    role: str = "operator"


# DTO used when updating an existing user
class UpdateUserDTO(BaseModel):
    full_name: str | None = None
    password: str | None = None
    role: str | None = None


# DTO returned to the client
class UserDTO(BaseModel):
    id: int
    email: EmailStr
    full_name: str
    role: str = "operator"

    class Config:
        from_attributes = True
