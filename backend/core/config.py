# backend/core/config.py

# ------------------------------------------------------------
# CONFIGURATION / SECRETS
# Reads secrets from environment variables, optionally loaded from
# backend/.env (never committed). See backend/.env.example.
# ------------------------------------------------------------

import os
import secrets
import logging

logger = logging.getLogger(__name__)

_ENV_PATH = os.path.join(os.path.dirname(__file__), "..", ".env")


def _load_env_file(path=_ENV_PATH):
    """Minimal .env loader (KEY=VALUE lines). Real environment variables win."""
    if not os.path.exists(path):
        return
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            key = key.strip()
            value = value.strip().strip('"').strip("'")
            os.environ.setdefault(key, value)


_load_env_file()

SECRET_KEY = os.getenv("SECRET_KEY")
if not SECRET_KEY:
    SECRET_KEY = secrets.token_urlsafe(48)
    logger.warning("SECRET_KEY not set; using a random key (logins reset on restart).")

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./app.db")

CORS_ALLOWED_ORIGINS = [
    o.strip()
    for o in os.getenv(
        "CORS_ALLOWED_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
    ).split(",")
    if o.strip()
]
