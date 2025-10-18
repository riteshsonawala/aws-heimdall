"""API routes."""

from fastapi import APIRouter

from app.api import accounts, health, actions

# Create main API router
api_router = APIRouter()

# Include sub-routers
api_router.include_router(health.router, tags=["health"])
api_router.include_router(accounts.router, prefix="/accounts", tags=["accounts"])
api_router.include_router(actions.router, prefix="/actions", tags=["actions"])

__all__ = ["api_router"]