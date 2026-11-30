"""API request/response schemas for data ingestion."""

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class IngestionJobBase(BaseModel):
    source: str = Field(..., max_length=64)
    company_ticker: Optional[str] = Field(default=None, max_length=32)
    status: str = Field(
        default="pending", pattern="^(pending|running|completed|failed|cancelled)$"
    )
    records_processed: int = Field(default=0)
    errors: List[str] = Field(default_factory=list)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)


class IngestionJobCreate(IngestionJobBase):
    pass


class IngestionJobUpdate(BaseModel):
    status: Optional[str] = Field(
        default=None, pattern="^(pending|running|completed|failed|cancelled)$"
    )
    records_processed: Optional[int] = None
    errors: Optional[List[str]] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    metadata: Optional[Dict[str, Any]] = None


class IngestionJobResponse(IngestionJobBase):
    id: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class IngestionRunRequest(BaseModel):
    source: str = Field(..., description="Source adapter name (e.g. 'sample')")
    company_ticker: Optional[str] = Field(
        default=None, description="Company ticker to ingest (all if omitted)"
    )


class IngestionRunResponse(BaseModel):
    job_id: str
    status: str
    message: str


class IngestionJobListResponse(BaseModel):
    items: List[IngestionJobResponse]
    total: int
    page: int
    page_size: int
    pages: int
