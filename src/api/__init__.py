"""API modules"""

from .routes import router as api_router
from .routes_api import router as api_videos_router
from .admin import router as admin_router

__all__ = ["api_router", "api_videos_router", "admin_router"]
