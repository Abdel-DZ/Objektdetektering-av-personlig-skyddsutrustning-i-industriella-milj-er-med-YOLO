# backend/api/auth_api.py

# ------------------------------------------------------------
# AUTHENTICATION ENDPOINTS
# Handles login, token generation and current user retrieval.
# ------------------------------------------------------------

from fastapi import APIRouter, HTTPException, Depends

# Import Services
from application.services.auth_service import AuthService
from core.security import get_current_user
from dto.auth_dto import LoginDTO, TokenDTO
from dto.user_dto import UserDTO

# Create API router instance for authentication endpoints
router = APIRouter(prefix="/auth", tags=["Auth"])


# Login endpoint
# Returns an access token if credentials are valid.
@router.post("/login", response_model=TokenDTO)
def login(data: LoginDTO):
    service = AuthService()
    token = service.login(data)

    if not token:
        raise HTTPException(status_code=401, detail="Invalid credentials")

    return token


# Get current authenticated user
# Returns the user extracted from the JWT token.
@router.get("/me", response_model=UserDTO)
def read_current_user(current_user=Depends(get_current_user)):
    return UserDTO.from_orm(current_user)
