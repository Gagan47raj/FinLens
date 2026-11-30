"""FinLens AI FastAPI application.

Modular monolith backend for the FinLens AI financial research platform.

Architecture:
- app/main.py: FastAPI app factory, middleware, lifespan events
- app/core/config.py: Pydantic-settings based configuration
- app/database.py: Motor async MongoDB connection
- app/api/v1/: Versioned REST API (health, companies, financial)
- app/schemas/: Pydantic API contracts
- app/models/: Domain data models
- app/repositories/: Database access layer
- app/services/: Business logic layer
"""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.endpoints.companies import router as companies_router
from app.api.v1.endpoints.comparison import router as comparison_router
from app.api.v1.endpoints.documents import router as documents_router
from app.api.v1.endpoints.earnings import router as earnings_router
from app.api.v1.endpoints.financial import router as financial_router
from app.api.v1.endpoints.financial_engine import router as financial_engine_router
from app.api.v1.endpoints.health import router as health_router
from app.api.v1.endpoints.ingestion import router as ingestion_router
from app.api.v1.endpoints.llm import router as llm_router
from app.api.v1.endpoints.rag import router as rag_router
from app.api.v1.endpoints.research import router as research_router
from app.api.v1.endpoints.risk import router as risk_router
from app.api.v1.endpoints.users import router as users_router
from app.core.config import settings
from app.database import close_mongo_connection, connect_to_mongo
from app.middleware.security import (
    RequestIDMiddleware,
    RequestSizeLimitMiddleware,
    SecurityHeadersMiddleware,
)
from app.repositories import company as company_repo
from app.repositories import earnings as earnings_repo
from app.repositories import financial as financial_repo
from app.repositories import ingestion as ingestion_repo
from app.repositories import risk as risk_repo
from app.repositories import user as user_repo


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan: connect to MongoDB and create indexes on startup."""
    await connect_to_mongo()
    await company_repo.ensure_company_indexes()
    await financial_repo.ensure_financial_indexes()
    await ingestion_repo.ensure_ingestion_indexes()
    await earnings_repo.ensure_earnings_indexes()
    await risk_repo.ensure_risk_indexes()
    await user_repo.ensure_user_indexes()
    await user_repo.ensure_watchlist_indexes()
    await user_repo.ensure_chat_session_indexes()
    await user_repo.ensure_chat_message_indexes()
    yield
    await close_mongo_connection()


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    app = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        description="FinLens AI - AI-powered financial research platform for Indian markets",
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        lifespan=lifespan,
    )

    # CORS middleware - restrict origins in production via configuration
    cors_origins = [
        origin.strip()
        for origin in settings.BACKEND_CORS_ORIGINS.split(",")
        if origin.strip()
    ]
    app.add_middleware(
        CORSMiddleware,
        allow_origins=cors_origins if cors_origins else ["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Security middleware - request ID, size limits, security headers
    app.add_middleware(SecurityHeadersMiddleware)
    app.add_middleware(RequestSizeLimitMiddleware)
    app.add_middleware(RequestIDMiddleware)

    # Include versioned API routes directly
    app.include_router(health_router, prefix=settings.API_V1_STR)
    app.include_router(companies_router, prefix=settings.API_V1_STR)
    app.include_router(comparison_router, prefix=settings.API_V1_STR)
    app.include_router(earnings_router, prefix=settings.API_V1_STR)
    app.include_router(financial_router, prefix=settings.API_V1_STR)
    app.include_router(risk_router, prefix=settings.API_V1_STR)
    app.include_router(users_router, prefix=settings.API_V1_STR)
    app.include_router(financial_engine_router, prefix=settings.API_V1_STR)
    app.include_router(documents_router, prefix=settings.API_V1_STR)
    app.include_router(ingestion_router, prefix=settings.API_V1_STR)
    app.include_router(llm_router, prefix=settings.API_V1_STR)
    app.include_router(rag_router, prefix=settings.API_V1_STR)
    app.include_router(research_router, prefix=settings.API_V1_STR)

    return app


app = create_app()
