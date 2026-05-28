# backend/api/__init__.py

# ------------------------------------------------------------
# API PACKAGE
# Exposes all FastAPI routers for external import.
# ------------------------------------------------------------

from .auth_api import router as auth_router
from .users_api import router as users_router
from .alerts_api import router as alerts_router
from .stats_api import router as stats_router
from .video_api import router as video_router
from .events_api import router as events_router
from .liveview_api import router as liveview_router  
from .engine_api import router as engine_router       

__all__ = [
    "auth_router",
    "users_router",
    "alerts_router",
    "stats_router",
    "video_router",
    "events_router",
    "liveview_router",   
    "engine_router",      
]