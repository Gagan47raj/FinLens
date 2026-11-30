"""API v1 router assembly.

Includes all version-1 sub-routers directly (health, companies, financial)
to avoid nested-router registration issues.
"""

from fastapi import APIRouter

from app.api.v1.endpoints.companies import router as companies_router
from app.api.v1.endpoints.financial import router as financial_router
from app.api.v1.endpoints.health import router as health_router

api_router = APIRouter()

api_router.include_router(health_router)
api_router.include_router(companies_router)
api_router.include_router(financial_router)

__all__ = ["api_router"]
