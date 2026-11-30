"""API request/response schemas for financial data.

Defines the API contracts and validation rules for financial periods,
statement line items, and computed metrics.
"""

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Financial Period Schemas
# ---------------------------------------------------------------------------


class FinancialPeriodBase(BaseModel):
    company_id: str = Field(..., min_length=1, max_length=32)
    period: str = Field(..., min_length=1, max_length=32)
    period_type: str = Field(..., pattern="^(annual|quarterly)$")
    fiscal_year: int = Field(..., ge=1900, le=2100)
    quarter: Optional[int] = Field(default=None, ge=1, le=4)
    start_date: datetime
    end_date: datetime
    publication_date: Optional[datetime] = None
    is_restated: bool = False
    statement_type: str = Field(default="consolidated", pattern="^(consolidated|standalone)$")
    source: str = Field(default="seed", max_length=64)


class FinancialPeriodCreate(FinancialPeriodBase):
    pass


class FinancialPeriodUpdate(BaseModel):
    period: Optional[str] = Field(default=None, min_length=1, max_length=32)
    period_type: Optional[str] = Field(default=None, pattern="^(annual|quarterly)$")
    fiscal_year: Optional[int] = Field(default=None, ge=1900, le=2100)
    quarter: Optional[int] = Field(default=None, ge=1, le=4)
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    publication_date: Optional[datetime] = None
    is_restated: Optional[bool] = None
    statement_type: Optional[str] = Field(default=None, pattern="^(consolidated|standalone)$")
    source: Optional[str] = Field(default=None, max_length=64)


class FinancialPeriodResponse(FinancialPeriodBase):
    id: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# ---------------------------------------------------------------------------
# Financial Statement Schemas
# ---------------------------------------------------------------------------


class FinancialStatementBase(BaseModel):
    company_id: str = Field(..., min_length=1, max_length=32)
    period_id: str = Field(..., min_length=1)
    line_item: str = Field(..., min_length=1, max_length=128)
    value: float
    unit: str = Field(default="INR_CR", max_length=32)
    statement_type: str = Field(..., pattern="^(profit_and_loss|balance_sheet|cash_flow)$")
    source: str = Field(default="seed", max_length=64)
    publication_date: Optional[datetime] = None


class FinancialStatementCreate(FinancialStatementBase):
    pass


class FinancialStatementUpdate(BaseModel):
    line_item: Optional[str] = Field(default=None, min_length=1, max_length=128)
    value: Optional[float] = None
    unit: Optional[str] = Field(default=None, max_length=32)
    statement_type: Optional[str] = Field(default=None, pattern="^(profit_and_loss|balance_sheet|cash_flow)$")
    source: Optional[str] = Field(default=None, max_length=64)
    publication_date: Optional[datetime] = None


class FinancialStatementResponse(FinancialStatementBase):
    id: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# ---------------------------------------------------------------------------
# Financial Metric Schemas
# ---------------------------------------------------------------------------


class FinancialMetricBase(BaseModel):
    company_id: str = Field(..., min_length=1, max_length=32)
    period_id: str = Field(..., min_length=1)
    metric_name: str = Field(..., min_length=1, max_length=64)
    value: Optional[float] = None
    unit: str = Field(default="PERCENT", max_length=32)
    formula: str = Field(default="", max_length=256)
    input_values: Dict[str, Any] = Field(default_factory=dict)
    reporting_periods: List[str] = Field(default_factory=list)
    validation_status: str = Field(default="verified", pattern="^(verified|pending|failed)$")
    source: str = Field(default="financial_engine", max_length=64)


class FinancialMetricCreate(FinancialMetricBase):
    pass


class FinancialMetricUpdate(BaseModel):
    metric_name: Optional[str] = Field(default=None, min_length=1, max_length=64)
    value: Optional[float] = None
    unit: Optional[str] = Field(default=None, max_length=32)
    formula: Optional[str] = Field(default=None, max_length=256)
    input_values: Optional[Dict[str, Any]] = None
    reporting_periods: Optional[List[str]] = None
    validation_status: Optional[str] = Field(default=None, pattern="^(verified|pending|failed)$")
    source: Optional[str] = Field(default=None, max_length=64)


class FinancialMetricResponse(FinancialMetricBase):
    id: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# ---------------------------------------------------------------------------
# List responses
# ---------------------------------------------------------------------------


class FinancialPeriodListResponse(BaseModel):
    items: List[FinancialPeriodResponse]
    total: int
    page: int
    page_size: int
    pages: int


class FinancialStatementListResponse(BaseModel):
    items: List[FinancialStatementResponse]
    total: int
    page: int
    page_size: int
    pages: int


class FinancialMetricListResponse(BaseModel):
    items: List[FinancialMetricResponse]
    total: int
    page: int
    page_size: int
    pages: int
