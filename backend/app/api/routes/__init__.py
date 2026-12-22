"""
API Routes package — registers all route handlers.
"""

from app.api.routes.auth import router as auth_router
from app.api.routes.health import router as health_router
from app.api.routes.interview import router as interview_router
from app.api.routes.coding import admin_router as coding_admin_router, router as coding_router

__all__ = ["auth_router", "health_router", "interview_router", "coding_router", "coding_admin_router"]
