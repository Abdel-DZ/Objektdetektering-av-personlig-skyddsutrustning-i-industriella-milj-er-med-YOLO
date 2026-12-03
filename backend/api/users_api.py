# backend/api/users_api.py

# ------------------------------------------------------------
# USER MANAGEMENT ENDPOINTS
# Handles user creation, retrieval, update and deletion.
# ------------------------------------------------------------

from fastapi import APIRouter, HTTPException, Depends

# Import Services
from application.services.users_service import UsersService
from core.security import get_current_user, require_role
from dto.user_dto import CreateUserDTO, UpdateUserDTO, UserDTO

# Create API router instance for user endpoints
router = APIRouter(prefix="/users", tags=["Users"])


# Get all users (admin only)
# Returns a list of all registered users.
@router.get("/")
def read_users(current_user=Depends(get_current_user)):
    service = UsersService()
    return service.get_all_users()


# Get user by ID (admin only)
# Returns a single user object.
@router.get("/{user_id}", response_model=UserDTO)
def read_user(user_id: int, current_user=Depends(get_current_user)):
    service = UsersService()
    user = service.get_user_by_id(user_id)

    # If user does not exist, return 404 error
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    return user


# Create new user
# Creates a new user in the system.
@router.post("/", response_model=UserDTO)
def create_user(data: CreateUserDTO, current_user=Depends(require_role("admin"))):
    service = UsersService()
    return service.create_user(data)


# Update user
# Updates an existing user.
@router.put("/{user_id}", response_model=UserDTO)
def update_user(user_id: int, data: UpdateUserDTO, current_user=Depends(require_role("admin"))):
    service = UsersService()
    return service.update_user(user_id, data)


# Delete user
# Removes a user from the system.
@router.delete("/{user_id}")
def delete_user(user_id: int, current_user=Depends(require_role("admin"))):
    service = UsersService()
    return service.delete_user(user_id)
