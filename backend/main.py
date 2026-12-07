# backend/main.py

# ------------------------------------------------------------
# FASTAPI ROOT APPLICATION
# Loads settings, initializes DB, mounts API routers and configures CORS.
# This is the main entry point for the backend server.
# ------------------------------------------------------------

import os

# Before torch / ultralytics: load GPU kernels on demand, not all at once
# (saves ~2.5 GB RAM and avoided crashes, see realtime/device.py)
os.environ.setdefault("CUDA_MODULE_LOADING", "LAZY")
# torch and OpenCV/numpy (conda) both bring Intel's OpenMP library; without
# this the process stops with "OMP: Error #15" when the first camera starts
os.environ.setdefault("KMP_DUPLICATE_LIB_OK", "TRUE")

import json
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# Load settings
with open("settings.json") as f:
    settings = json.load(f)

# Secrets and CORS come from environment / backend/.env
from core.config import CORS_ALLOWED_ORIGINS

# Import API routers
from api.auth_api import router as auth_router
from api.users_api import router as users_router
from api.alerts_api import router as alerts_router
from api.stats_api import router as stats_router
from api.video_api import router as video_router
from api.events_api import router as events_router
from api.liveview_api import router as liveview_router
from api.engine_api import router as engine_router
from api.incident_api import router as incident_router
from api.notification_api import router as notification_router
from api.camera_api import router as camera_router
from api.system_api import router as system_router
# DISABLED: realtime_api conflicts with liveview_api on ws://realtime/ws
# from api.realtime_api import router as realtime_router

# ------------------------------------------------------------
# DATABASE INITIALIZATION
# Import all models so Base knows about them, then create tables
# ------------------------------------------------------------
from infrastructure.persistence.db import Base, engine, ensure_schema
from domain.entities.users import User
from domain.entities.alerts import Alert
from domain.entities.events import Event
from domain.entities.incident import Incident
from domain.entities.person_compliance import PersonCompliance  # noqa: F401 (creates table)
from domain.entities.notification_settings import NotificationSettings  # noqa: F401
from domain.entities.camera import Camera  # noqa: F401
from domain.entities.stats_daily import StatsDaily, CameraStatsDaily  # noqa: F401
from domain.entities.daily_summary import DailySummary  # noqa: F401

Base.metadata.create_all(bind=engine)
ensure_schema()

# Root FastAPI application
app = FastAPI(
    title="SafetyVision Backend",
    description="Backend API for real-time safety monitoring dashboard",
    version="1.0.0",
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount routers
app.include_router(auth_router)
app.include_router(users_router)
app.include_router(alerts_router)
app.include_router(stats_router)
app.include_router(video_router)
app.include_router(events_router)
app.include_router(liveview_router)
app.include_router(engine_router)
app.include_router(incident_router)
app.include_router(notification_router)
app.include_router(camera_router)
app.include_router(system_router)
# DISABLED: app.include_router(realtime_router)


@app.get("/health")
def health():
    return {"status": "ok", "message": "SafetyVision backend is running"}


# ------------------------------------------------------------
# THE WEB APP ITSELF
# After `npm run build` the finished frontend is in frontend/dist; the
# backend then serves it too, so the whole system is one address
# (https://<computer>:8443). Without a build, "/" only reports status.
# FRONTEND_DIST overrides the folder.
# ------------------------------------------------------------
_DIST = os.path.abspath(os.getenv("FRONTEND_DIST") or
                        os.path.join(os.path.dirname(__file__), "..", "frontend", "dist"))
if os.path.isfile(os.path.join(_DIST, "index.html")):
    from fastapi.staticfiles import StaticFiles
    # Mounted last: every API route above is matched first
    app.mount("/", StaticFiles(directory=_DIST, html=True), name="frontend")
else:
    @app.get("/")
    def root():
        return health()


# ------------------------------------------------------------
# CAMERAS — every enabled camera runs in the background from start-up,
# so alarms do not depend on someone having the Live View open.
# PPE_START_CAMERAS=0 turns this off (tests).
# ------------------------------------------------------------
@app.on_event("startup")
def _start_backups():
    if os.environ.get("PPE_START_CAMERAS", "1") != "0":
        from engine.backup import start_daily_backups
        from engine.retention import start_retention
        start_daily_backups()
        start_retention()          # GDPR: old detailed logs -> anonymous totals


@app.on_event("startup")
def _start_cameras():
    if os.environ.get("PPE_START_CAMERAS", "1") != "0":
        import threading
        from engine.camera_worker import start_cameras
        threading.Thread(target=start_cameras, name="start-cameras", daemon=True).start()


@app.on_event("shutdown")
def _stop_cameras():
    from engine.camera_worker import stop_all
    from engine.backup import stop_daily_backups
    from engine.retention import stop_retention
    stop_all()
    stop_daily_backups()
    stop_retention()
