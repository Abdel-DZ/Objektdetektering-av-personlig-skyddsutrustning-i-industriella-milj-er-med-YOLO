# backend/dto/auth_dto.py

# ------------------------------------------------------------
# AUTH DATA TRANSFER OBJECTS
# Defines request and response models for authentication.
# ------------------------------------------------------------

from pydantic import BaseModel, EmailStr


# DTO used when logging in
class LoginDTO(BaseModel):
    email: EmailStr
    password: str


# DTO returned after successful login
class TokenDTO(BaseModel):
    access_token: str
    token_type: str = "bearer"
