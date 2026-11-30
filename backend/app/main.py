"""FinLens AI FastAPI application.

Modular monolith backend for the FinLens AI financial research platform.

Architecture:
- app/main.py: FastAPI app factory, middleware, lifespan events
- app/core/config.py: pydantic-settings based configuration
- app/database.py: Motor async MongoDB connection
- app/api/v1/: REST API routes (versioned)
- app/schemas/: Pydantic request/response contracts
- app/models/: Domain data models
- app/repositories/: Database access layer
- app/services/: Business logic layer
"""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import api_router
from app.core.config import settings
from app.database import close_mongo_connection, connect_to_mongo


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan: connect to MongoDB on startup, close on shutdown."""
    await connect_to_mongo()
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

    # Include versioned API routes
    app.include_router(api_router, prefix=settings.API_V1_STR)

    return app


app = create_app()
