# backend/domain/entities/user.py

# ------------------------------------------------------------
# USER DATABASE MODEL
# SQLAlchemy ORM mapping for the users table.
# ------------------------------------------------------------

from sqlalchemy import Column, Integer, String
from infrastructure.persistence.db import Base


class User(Base):
    __tablename__ = "users"

    # Primary key identifier
    id = Column(Integer, primary_key=True, index=True)

    # Unique email address
    email = Column(String, unique=True, index=True)

    # Hashed password
    password = Column(String)

    # Full name of the user
    full_name = Column(String)

    # Role: admin / manager / operator (controls page and API access)
    role = Column(String, nullable=False, default="operator", server_default="operator")
