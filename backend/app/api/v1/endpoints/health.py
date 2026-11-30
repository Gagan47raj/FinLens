"""Health check endpoint."""

from typing import Any, Dict

from fastapi import APIRouter

from app.core.config import settings
from app.database import get_database

router = APIRouter()


@router.get("/health", tags=["health"])
async def health() -> Dict[str, Any]:
    """Health check endpoint. Verifies API and database connectivity."""
    db_status = "disconnected"
    try:
        db = get_database()
        await db.command("ping")
        db_status = "connected"
    except Exception:
        db_status = "disconnected"

    return {
        "status": "ok",
        "version": settings.APP_VERSION,
        "environment": settings.ENVIRONMENT,
        "database": db_status,
        "services": {
            "api": "ok",
            "mongodb": db_status,
            "chromadb": "not_configured",
        },
    }
