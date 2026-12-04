# backend/infrastructure/persistence/db.py

# ------------------------------------------------------------
# DATABASE CONTEXT
# Creates engine, session factory and Base class.
# ------------------------------------------------------------

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import sessionmaker, declarative_base

from core.config import DATABASE_URL

# Create SQLAlchemy engine (check_same_thread is SQLite-only)
engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {},
)

# Session factory
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)

# Base class for ORM models
Base = declarative_base()


# Dependency to get a database session
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# Add columns introduced after the first release to existing databases
# (create_all only creates missing tables, never missing columns)
def ensure_schema():
    insp = inspect(engine)
    if "users" in insp.get_table_names():
        cols = {c["name"] for c in insp.get_columns("users")}
        if "role" not in cols:
            with engine.begin() as conn:
                conn.execute(text(
                    "ALTER TABLE users ADD COLUMN role VARCHAR NOT NULL DEFAULT 'operator'"
                ))
    # AI review columns on the per-person log
    if "person_compliance" in insp.get_table_names():
        cols = {c["name"] for c in insp.get_columns("person_compliance")}
        with engine.begin() as conn:
            for col, kind in (("ai_verdict", "VARCHAR"), ("ai_reason", "VARCHAR"),
                              ("notify_status", "VARCHAR"), ("notify_detail", "VARCHAR"),
                              ("notified_at", "DATETIME")):
                if col not in cols:
                    conn.execute(text(f"ALTER TABLE person_compliance ADD COLUMN {col} {kind}"))
            if "camera_id" not in cols:
                conn.execute(text("ALTER TABLE person_compliance ADD COLUMN camera_id INTEGER"))
    # Camera on incidents (multi-camera)
    if "incidents" in insp.get_table_names():
        cols = {c["name"] for c in insp.get_columns("incidents")}
        if "camera_id" not in cols:
            with engine.begin() as conn:
                conn.execute(text("ALTER TABLE incidents ADD COLUMN camera_id INTEGER"))
    # Per-camera settings
    if "cameras" in insp.get_table_names():
        cols = {c["name"] for c in insp.get_columns("cameras")}
        with engine.begin() as conn:
            for col in ("ppe_profile", "sahi"):
                if col not in cols:
                    conn.execute(text(f"ALTER TABLE cameras ADD COLUMN {col} VARCHAR"))
