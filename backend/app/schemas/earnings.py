"""API request/response schemas for earnings intelligence."""

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Earnings Call Schemas
# ---------------------------------------------------------------------------


class EarningsCallBase(BaseModel):
    company_id: str = Field(..., min_length=1, max_length=64)
    ticker: str = Field(..., min_length=1, max_length=32)
    call_type: str = Field(default="quarterly", max_length=32)
    fiscal_year: int = Field(..., ge=1900, le=2100)
    quarter: Optional[int] = Field(default=None, ge=1, le=4)
    call_date: Optional[datetime] = None
    transcript_url: Optional[str] = Field(default=None, max_length=512)
    transcript_source: Optional[str] = Field(default=None, max_length=128)
    metadata: Dict[str, Any] = Field(default_factory=dict)


class EarningsCallCreate(EarningsCallBase):
    pass


class EarningsCallUpdate(BaseModel):
    call_type: Optional[str] = Field(default=None, max_length=32)
    fiscal_year: Optional[int] = Field(default=None, ge=1900, le=2100)
    quarter: Optional[int] = Field(default=None, ge=1, le=4)
    call_date: Optional[datetime] = None
    transcript_url: Optional[str] = Field(default=None, max_length=512)
    transcript_source: Optional[str] = Field(default=None, max_length=128)
    transcript_text: Optional[str] = None
    is_processed: Optional[bool] = None
    processing_status: Optional[str] = Field(default=None, max_length=32)
    processing_error: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None


class EarningsCallResponse(EarningsCallBase):
    id: str
    transcript_text: Optional[str] = None
    is_processed: bool
    processing_status: str
    processing_error: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class EarningsCallListResponse(BaseModel):
    items: List[EarningsCallResponse]
    total: int
    page: int
    page_size: int
    pages: int


# ---------------------------------------------------------------------------
# Management Guidance Schemas
# ---------------------------------------------------------------------------


class ManagementGuidanceBase(BaseModel):
    earnings_call_id: Optional[str] = Field(default=None, max_length=64)
    company_id: str = Field(..., min_length=1, max_length=64)
    ticker: str = Field(..., min_length=1, max_length=32)
    guidance_category: str = Field(
        ..., max_length=64, description="revenue, margin, growth, capex, etc."
    )
    statement_text: str = Field(..., min_length=1, description="Original statement text")
    statement_date: Optional[datetime] = None
    expected_value: Optional[float] = None
    expected_value_unit: Optional[str] = Field(default=None, max_length=32)
    target_period: Optional[str] = Field(default=None, max_length=64)
    conditions: Optional[str] = None
    is_explicit_numerical: bool = False
    is_conditional: bool = False
    is_aspirational: bool = False
    source_document: Optional[str] = Field(default=None, max_length=256)
    source_page: Optional[int] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)


class ManagementGuidanceCreate(ManagementGuidanceBase):
    pass


class ManagementGuidanceUpdate(BaseModel):
    guidance_category: Optional[str] = Field(default=None, max_length=64)
    statement_text: Optional[str] = None
    statement_date: Optional[datetime] = None
    expected_value: Optional[float] = None
    expected_value_unit: Optional[str] = Field(default=None, max_length=32)
    target_period: Optional[str] = Field(default=None, max_length=64)
    conditions: Optional[str] = None
    is_explicit_numerical: Optional[bool] = None
    is_conditional: Optional[bool] = None
    is_aspirational: Optional[bool] = None
    source_document: Optional[str] = Field(default=None, max_length=256)
    source_page: Optional[int] = None
    metadata: Optional[Dict[str, Any]] = None


class ManagementGuidanceResponse(ManagementGuidanceBase):
    id: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class ManagementGuidanceListResponse(BaseModel):
    items: List[ManagementGuidanceResponse]
    total: int
    page: int
    page_size: int
    pages: int


# ---------------------------------------------------------------------------
# Guidance Outcome Schemas
# ---------------------------------------------------------------------------


class GuidanceOutcomeBase(BaseModel):
    guidance_id: str = Field(..., min_length=1, max_length=64)
    company_id: str = Field(..., min_length=1, max_length=64)
    ticker: str = Field(..., min_length=1, max_length=32)
    actual_value: Optional[float] = None
    actual_value_unit: Optional[str] = Field(default=None, max_length=32)
    actual_period: Optional[str] = Field(default=None, max_length=64)
    outcome_date: Optional[datetime] = None
    achievement_status: str = Field(
        default="pending", max_length=32,
        description="achieved, missed, partially_achieved, pending, withdrawn, unverifiable"
    )
    achievement_explanation: Optional[str] = None
    context_notes: Optional[str] = None
    data_source: Optional[str] = Field(default=None, max_length=128)
    metadata: Dict[str, Any] = Field(default_factory=dict)


class GuidanceOutcomeCreate(GuidanceOutcomeBase):
    pass


class GuidanceOutcomeUpdate(BaseModel):
    actual_value: Optional[float] = None
    actual_value_unit: Optional[str] = Field(default=None, max_length=32)
    actual_period: Optional[str] = Field(default=None, max_length=64)
    outcome_date: Optional[datetime] = None
    achievement_status: Optional[str] = Field(default=None, max_length=32)
    achievement_explanation: Optional[str] = None
    context_notes: Optional[str] = None
    data_source: Optional[str] = Field(default=None, max_length=128)
    metadata: Optional[Dict[str, Any]] = None


class GuidanceOutcomeResponse(GuidanceOutcomeBase):
    id: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class GuidanceOutcomeListResponse(BaseModel):
    items: List[GuidanceOutcomeResponse]
    total: int
    page: int
    page_size: int
    pages: int


# ---------------------------------------------------------------------------
# Earnings Call Processing Schemas
# ---------------------------------------------------------------------------


class EarningsCallProcessRequest(BaseModel):
    """Request to process an earnings call transcript."""

    call_id: str
    extract_guidance: bool = True
    generate_summary: bool = True


class EarningsCallProcessResponse(BaseModel):
    call_id: str
    guidance_extracted: int
    summary_generated: bool
    errors: List[str] = Field(default_factory=list)
