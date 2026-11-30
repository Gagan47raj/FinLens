"""Stock comparison API endpoints.

Provides period-aligned comparison of financial metrics across multiple
companies. All calculations use deterministic financial engine data.
"""

from typing import Any, Dict, List, Optional

from fastapi import APIRouter, HTTPException, Query, status
from pydantic import BaseModel

from app.services.comparison import ComparisonService

router = APIRouter()


class ComparisonRequest(BaseModel):
    """Request body for comparing companies."""

    company_ids: List[str]
    metric_names: List[str]
    period_type: Optional[str] = Query(
        None, description="'annual' or 'quarterly'"
    )
    limit_periods: int = Query(5, ge=1, le=20, description="Max periods")


class ComparisonSummaryRequest(BaseModel):
    """Request body for single-period comparison summary."""

    company_ids: List[str]
    metric_names: List[str]
    period: str


@router.post(
    "/comparison",
    response_model=Dict[str, Any],
    tags=["comparison"],
)
async def compare_companies(
    request: ComparisonRequest,
) -> Dict[str, Any]:
    """Compare multiple companies across metrics and periods.

    Comparison is period-aligned — companies are compared on the same
    reporting periods. If companies have different reporting periods, the
    difference is clearly indicated in alignment_notes.

    Example body:
    {
        "company_ids": ["REL001", "TCS001"],
        "metric_names": ["revenue_growth_yoy", "net_profit_margin", "roe"],
        "period_type": "annual",
        "limit_periods": 5
    }
    """
    try:
        result = await ComparisonService.compare_companies(
            company_ids=request.company_ids,
            metric_names=request.metric_names,
            period_type=request.period_type,
            limit_periods=request.limit_periods,
        )
        return result

    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Comparison failed: {exc}",
        )


@router.post(
    "/comparison/summary",
    response_model=Dict[str, Any],
    tags=["comparison"],
)
async def comparison_summary(
    request: ComparisonSummaryRequest,
) -> Dict[str, Any]:
    """Get a summary comparison for a single period across companies.

    Returns the latest available values for each metric per company,
    along with min/max/average across companies for context.
    """
    try:
        result = await ComparisonService.get_comparison_summary(
            company_ids=request.company_ids,
            metric_names=request.metric_names,
            period=request.period,
        )
        return result

    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Comparison summary failed: {exc}",
        )


@router.get(
    "/comparison/metrics",
    response_model=Dict[str, Any],
    tags=["comparison"],
)
async def list_comparison_metrics() -> Dict[str, Any]:
    """List all available comparison metrics with descriptions."""
    from app.services.comparison import ComparisonService

    metrics = [
        "revenue_growth_yoy",
        "revenue_growth_qoq",
        "earnings_growth_yoy",
        "cagr",
        "ebitda_margin",
        "operating_margin",
        "net_profit_margin",
        "roe",
        "roce",
        "debt_to_equity",
        "interest_coverage_ratio",
        "current_ratio",
        "free_cash_flow",
        "cash_conversion",
        "net_interest_margin",
        "gross_npa",
        "net_npa",
        "casa_ratio",
        "capital_adequacy_ratio",
        "provision_coverage_ratio",
        "credit_growth",
        "deposit_growth",
    ]

    metric_list = [
        {
            "name": m,
            "description": ComparisonService._metric_description(m),
        }
        for m in metrics
    ]

    return {
        "metrics": metric_list,
        "count": len(metric_list),
    }
