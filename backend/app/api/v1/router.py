"""API v1 router assembly."""

from fastapi import APIRouter

from app.api.v1.endpoints import api_router as _endpoints_router

api_router = APIRouter()
api_router.include_router(_endpoints_router)

__all__ = ["api_router"]
