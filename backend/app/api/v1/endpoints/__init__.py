"""Endpoints package for API v1.

Assembles all version-1 endpoint routers into a single router exposed to the
main API router. Intentionally does not import from app.api.v1.router to avoid
circular imports.
"""

from fastapi import APIRouter

from app.api.v1.endpoints.companies import router as companies_router
from app.api.v1.endpoints.documents import router as documents_router
from app.api.v1.endpoints.financial import router as financial_router
from app.api.v1.endpoints.financial_engine import router as financial_engine_router
from app.api.v1.endpoints.health import router as health_router
from app.api.v1.endpoints.ingestion import router as ingestion_router
from app.api.v1.endpoints.llm import router as llm_router
from app.api.v1.endpoints.rag import router as rag_router

api_router = APIRouter()

api_router.include_router(health_router)
api_router.include_router(companies_router)
api_router.include_router(documents_router)
api_router.include_router(financial_router)
api_router.include_router(financial_engine_router)
api_router.include_router(ingestion_router)
api_router.include_router(llm_router)
api_router.include_router(rag_router)

__all__ = ["api_router"]
