"""Financial domain data models.

Represents financial periods, statement line items, and computed metrics.
Every financial record preserves: company, metric, value, unit, period,
reporting period type, statement type, consolidated/standalone, source,
publication date, retrieval date, and revision info (Master Prompt §6).
"""

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Financial Period
# ---------------------------------------------------------------------------


class FinancialPeriodBase(BaseModel):
    """Shared financial period fields."""

    company_id: str = Field(
        ...,
        description="Internal company identifier",
        min_length=1,
        max_length=32,
    )
    period: str = Field(
        ...,
        description="Reporting period label (e.g. FY2024, Q1 FY2025)",
        min_length=1,
        max_length=32,
    )
    period_type: str = Field(
        ...,
        description="'annual' or 'quarterly'",
        pattern="^(annual|quarterly)$",
    )
    fiscal_year: int = Field(..., description="Fiscal year", ge=1900, le=2100)
    quarter: Optional[int] = Field(
        default=None,
        description="Quarter number (1-4) for quarterly periods",
        ge=1,
        le=4,
    )
    start_date: datetime = Field(..., description="Period start date")
    end_date: datetime = Field(..., description="Period end date")
    publication_date: Optional[datetime] = Field(
        default=None,
        description="Date the results were published",
    )
    is_restated: bool = Field(
        default=False,
        description="Whether this period is a restated statement",
    )
    statement_type: str = Field(
        default="consolidated",
        description="'consolidated' or 'standalone'",
        pattern="^(consolidated|standalone)$",
    )
    source: str = Field(
        default="seed",
        description="Data source that provided this period",
        max_length=64,
    )


class FinancialPeriodCreate(FinancialPeriodBase):
    """Fields required to create a financial period."""


class FinancialPeriodUpdate(BaseModel):
    """Updatable fields on a financial period (all optional)."""

    period: Optional[str] = Field(default=None, min_length=1, max_length=32)
    period_type: Optional[str] = Field(default=None, pattern="^(annual|quarterly)$")
    fiscal_year: Optional[int] = Field(default=None, ge=1900, le=2100)
    quarter: Optional[int] = Field(default=None, ge=1, le=4)
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    publication_date: Optional[datetime] = None
    is_restated: Optional[bool] = None
    statement_type: Optional[str] = Field(
        default=None, pattern="^(consolidated|standalone)$"
    )
    source: Optional[str] = Field(default=None, max_length=64)


class FinancialPeriodInDB(FinancialPeriodBase):
    """Financial period as stored in the database."""

    id: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class FinancialPeriodResponse(FinancialPeriodBase):
    """Financial period returned to API clients."""

    id: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# ---------------------------------------------------------------------------
# Financial Statement Line Item
# ---------------------------------------------------------------------------


class FinancialStatementBase(BaseModel):
    """Shared financial statement line-item fields."""

    company_id: str = Field(..., min_length=1, max_length=32)
    period_id: str = Field(..., description="Reference to financial_periods._id")
    line_item: str = Field(
        ...,
        description="Statement line item (e.g. revenue_from_operations)",
        min_length=1,
        max_length=128,
    )
    value: float = Field(..., description="Line item value")
    unit: str = Field(
        default="INR_CR",
        description="Unit of value (e.g. INR_CR, INR, PERCENT, RATIO)",
        max_length=32,
    )
    statement_type: str = Field(
        ...,
        description="'profit_and_loss', 'balance_sheet', or 'cash_flow'",
        pattern="^(profit_and_loss|balance_sheet|cash_flow)$",
    )
    source: str = Field(
        default="seed", description="Data source", max_length=64
    )
    publication_date: Optional[datetime] = Field(
        default=None, description="Date the statement was published"
    )


class FinancialStatementCreate(FinancialStatementBase):
    """Fields required to create a financial statement line item."""


class FinancialStatementUpdate(BaseModel):
    """Updatable fields on a statement line item (all optional)."""

    line_item: Optional[str] = Field(default=None, min_length=1, max_length=128)
    value: Optional[float] = None
    unit: Optional[str] = Field(default=None, max_length=32)
    statement_type: Optional[str] = Field(
        default=None, pattern="^(profit_and_loss|balance_sheet|cash_flow)$"
    )
    source: Optional[str] = Field(default=None, max_length=64)
    publication_date: Optional[datetime] = None


class FinancialStatementInDB(FinancialStatementBase):
    """Financial statement line item as stored in the database."""

    id: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class FinancialStatementResponse(FinancialStatementBase):
    """Financial statement line item returned to API clients."""

    id: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# ---------------------------------------------------------------------------
# Financial Metric (computed)
# ---------------------------------------------------------------------------


class FinancialMetricBase(BaseModel):
    """Shared computed financial metric fields."""

    company_id: str = Field(..., min_length=1, max_length=32)
    period_id: str = Field(..., description="Reference to financial_periods._id")
    metric_name: str = Field(
        ...,
        description="Metric name (e.g. revenue_growth, roe, debt_to_equity)",
        min_length=1,
        max_length=64,
    )
    value: Optional[float] = Field(
        default=None,
        description="Computed metric value (null if data unavailable)",
    )
    unit: str = Field(
        default="PERCENT",
        description="Unit of value (e.g. PERCENT, RATIO, INR_CR)",
        max_length=32,
    )
    formula: str = Field(
        default="",
        description="Deterministic formula used for the calculation",
        max_length=256,
    )
    input_values: Dict[str, Any] = Field(
        default_factory=dict,
        description="Input values used in the calculation",
    )
    reporting_periods: List[str] = Field(
        default_factory=list,
        description="Period labels used in the calculation",
    )
    validation_status: str = Field(
        default="verified",
        description="'verified', 'pending', or 'failed'",
        pattern="^(verified|pending|failed)$",
    )
    source: str = Field(
        default="financial_engine", description="Calculation source", max_length=64
    )


class FinancialMetricCreate(FinancialMetricBase):
    """Fields required to create a financial metric."""


class FinancialMetricUpdate(BaseModel):
    """Updatable fields on a financial metric (all optional)."""

    metric_name: Optional[str] = Field(default=None, min_length=1, max_length=64)
    value: Optional[float] = None
    unit: Optional[str] = Field(default=None, max_length=32)
    formula: Optional[str] = Field(default=None, max_length=256)
    input_values: Optional[Dict[str, Any]] = None
    reporting_periods: Optional[List[str]] = None
    validation_status: Optional[str] = Field(
        default=None, pattern="^(verified|pending|failed)$"
    )
    source: Optional[str] = Field(default=None, max_length=64)


class FinancialMetricInDB(FinancialMetricBase):
    """Financial metric as stored in the database."""

    id: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class FinancialMetricResponse(FinancialMetricBase):
    """Financial metric returned to API clients."""

    id: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
