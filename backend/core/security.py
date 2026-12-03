# backend/core/security.py

# ------------------------------------------------------------
# SECURITY UTILITIES
# Handles password hashing, verification and JWT token creation.
# ------------------------------------------------------------

from datetime import datetime, timedelta
from jose import jwt, JWTError
from passlib.context import CryptContext
from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from infrastructure.persistence.db import get_db
from infrastructure.repositories.user_repository_impl import UserRepositoryImpl

# JWT settings
from core.config import SECRET_KEY
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60

# Password hashing context
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# OAuth2 scheme
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


# Hash password
def hash_password(password: str):
    return pwd_context.hash(password)


# Verify password
def verify_password(plain: str, hashed: str):
    return pwd_context.verify(plain, hashed)


# Create JWT token
def create_access_token(data: dict):
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


# Look up the user a JWT belongs to; returns None if the token is invalid
def get_user_from_token(token: str, db):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id = int(payload.get("sub"))
    except (JWTError, TypeError, ValueError):
        return None
    return UserRepositoryImpl(db).get_user(user_id)


# Get current user from token (FastAPI dependency for REST endpoints)
def get_current_user(token: str = Depends(oauth2_scheme), db=Depends(get_db)):
    user = get_user_from_token(token, db)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    return user


# Dependency factory: only allow users with one of the given roles
def require_role(*roles: str):
    allowed = {r.lower() for r in roles}

    def checker(current_user=Depends(get_current_user)):
        if (current_user.role or "").lower() not in allowed:
            raise HTTPException(status_code=403, detail="Not allowed for your role")
        return current_user

    return checker
