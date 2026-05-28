# backend/api/main_api.py

# ------------------------------------------------------------
# FASTAPI MAIN APPLICATION
# Initializes the FastAPI server, loads routers, configures CORS,
# and prepares backend services.
# ------------------------------------------------------------

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .auth_api import router as auth_router
from .users_api import router as users_router
from .alerts_api import router as alerts_router
from .stats_api import router as stats_router
from .video_api import router as video_router
from .events_api import router as events_router

app = FastAPI(
    title="SafetyVision Backend",
    description="Backend API for real-time safety monitoring dashboard",
    version="1.0.0",
)

# CORS configuration (dev: allow all)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(auth_router, prefix="/auth", tags=["Auth"])
app.include_router(users_router, prefix="/users", tags=["Users"])
app.include_router(alerts_router, prefix="/alerts", tags=["Alerts"])
app.include_router(stats_router, prefix="/stats", tags=["Stats"])
app.include_router(video_router, prefix="/video", tags=["Video"])
app.include_router(events_router, prefix="/events", tags=["Events"])


@app.get("/")
def root():
    return {"status": "ok", "message": "SafetyVision backend is running"}
