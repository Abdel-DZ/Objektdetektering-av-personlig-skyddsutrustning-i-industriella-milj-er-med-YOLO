# backend/create_user.py

# ------------------------------------------------------------
# CREATE USER (command line)
# Creates the first admin (or any user) directly in the database,
# since the /users API itself requires an admin to be logged in.
#
# Run from the backend/ folder:
#   python create_user.py admin@example.com "Full Name" admin
# The password is asked for interactively (not stored in shell history).
# Run it again with an existing email to set a new password (forgotten).
# ------------------------------------------------------------

import sys
import getpass

from infrastructure.persistence.db import Base, engine, SessionLocal, ensure_schema
from domain.entities.users import User
from dto.user_dto import CreateUserDTO
from application.validators.user_validator import UserValidator, VALID_ROLES
from infrastructure.repositories.user_repository_impl import UserRepositoryImpl


def main():
    if len(sys.argv) != 4:
        print('Usage: python create_user.py <email> "<full name>" <role>')
        print(f"Roles: {', '.join(sorted(VALID_ROLES))}")
        sys.exit(1)

    email, full_name, role = sys.argv[1], sys.argv[2], sys.argv[3].lower()

    password = getpass.getpass("Password: ")
    if password != getpass.getpass("Repeat password: "):
        print("Passwords do not match.")
        sys.exit(1)

    Base.metadata.create_all(bind=engine)
    ensure_schema()

    data = CreateUserDTO(email=email, password=password, full_name=full_name, role=role)
    try:
        UserValidator.validate_create(data)
    except ValueError as e:
        print(f"Error: {e}")
        sys.exit(1)

    db = SessionLocal()
    try:
        repo = UserRepositoryImpl(db)
        existing = repo.get_user_by_email(email)
        if existing:
            # Same email again = set a new password (forgotten password)
            from core.security import hash_password
            existing.password = hash_password(password)
            db.commit()
            print(f"New password set for {email} (role {existing.role}, role not changed)")
            return
        user = repo.create_user(data)
        print(f"Created user id={user.id} email={user.email} role={user.role}")
    finally:
        db.close()


if __name__ == "__main__":
    main()
