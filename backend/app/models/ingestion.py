"""Ingestion job data models.

Tracks ingestion pipeline runs for auditability and observability.
"""

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class IngestionJobBase(BaseModel):
    """Shared ingestion job fields."""

    source: str = Field(..., description="Data source name", max_length=64)
    company_ticker: Optional[str] = Field(
        default=None, description="Company ticker being ingested", max_length=32
    )
    status: str = Field(
        default="pending",
        description="'pending', 'running', 'completed', 'failed', 'cancelled'",
        pattern="^(pending|running|completed|failed|cancelled)$",
    )
    records_processed: int = Field(
        default=0, description="Number of records successfully stored"
    )
    errors: List[str] = Field(
        default_factory=list, description="Error messages from the run"
    )
    started_at: Optional[datetime] = Field(
        default=None, description="Job start timestamp"
    )
    completed_at: Optional[datetime] = Field(
        default=None, description="Job completion timestamp"
    )
    metadata: Dict[str, Any] = Field(
        default_factory=dict, description="Additional job metadata"
    )


class IngestionJobCreate(IngestionJobBase):
    """Fields required to create an ingestion job."""


class IngestionJobUpdate(BaseModel):
    """Updatable fields on an ingestion job (all optional)."""

    status: Optional[str] = Field(
        default=None, pattern="^(pending|running|completed|failed|cancelled)$"
    )
    records_processed: Optional[int] = None
    errors: Optional[List[str]] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    metadata: Optional[Dict[str, Any]] = None


class IngestionJobInDB(IngestionJobBase):
    """Ingestion job as stored in the database."""

    id: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class IngestionJobResponse(IngestionJobBase):
    """Ingestion job returned to API clients."""

    id: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class IngestionJobStatus:
    """Status constants for ingestion jobs."""

    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
