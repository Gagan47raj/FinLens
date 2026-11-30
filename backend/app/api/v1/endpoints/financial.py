"""Financial data API endpoints."""

from typing import Any, Dict, List, Optional

from fastapi import APIRouter, HTTPException, Query, status

from app.schemas.financial import (
    FinancialMetricCreate,
    FinancialMetricResponse,
    FinancialMetricListResponse,
    FinancialPeriodCreate,
    FinancialPeriodResponse,
    FinancialPeriodListResponse,
    FinancialStatementCreate,
    FinancialStatementResponse,
    FinancialStatementListResponse,
)
from app.services.financial import FinancialService

router = APIRouter()


# ---------------------------------------------------------------------------
# Seed sample financial data
# ---------------------------------------------------------------------------


@router.post(
    "/financial/seed",
    response_model=Dict[str, Any],
    status_code=status.HTTP_201_CREATED,
    tags=["financial"],
)
async def seed_sample_financial_data() -> Dict[str, Any]:
    """Seed sample financial periods and statements for all companies.

    Source is marked "sample" so it is clearly not real ingested data.
    Idempotent: existing periods are skipped.
    """
    # Get all company IDs from the company repository
    from app.repositories.company import list_companies as list_companies_repo

    companies = await list_companies_repo()
    company_ids = [c.id for c in companies]
    result = await FinancialService.seed_sample_financial_data(company_ids)
    return {
        "message": "Sample financial data seeded",
        "periods_created": result["periods"],
        "statements_created": result["statements"],
        "companies": len(company_ids),
    }


# ---------------------------------------------------------------------------
# Financial Periods
# ---------------------------------------------------------------------------


@router.post(
    "/financial/periods",
    response_model=Dict[str, Any],
    status_code=status.HTTP_201_CREATED,
    tags=["financial"],
)
async def create_financial_period(data: FinancialPeriodCreate) -> Dict[str, Any]:
    """Create a financial reporting period."""
    try:
        return await FinancialService.create_period(data)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


@router.get(
    "/financial/periods",
    response_model=Dict[str, Any],
    tags=["financial"],
)
async def list_financial_periods(
    company_id: Optional[str] = Query(
        None, description="Filter by company ID"
    ),
    period_type: Optional[str] = Query(
        None, description="'annual' or 'quarterly'"
    ),
    fiscal_year: Optional[int] = Query(None, description="Fiscal year"),
    skip: int = Query(0, ge=0, description="Records to skip"),
    limit: int = Query(50, ge=1, le=200, description="Max records"),
) -> Dict[str, Any]:
    """List financial periods with pagination and filtering."""
    return await FinancialService.list_periods(
        company_id=company_id,
        period_type=period_type,
        fiscal_year=fiscal_year,
        skip=skip,
        limit=limit,
    )


@router.get(
    "/financial/periods/{period_id}",
    response_model=Dict[str, Any],
    tags=["financial"],
)
async def get_financial_period(period_id: str) -> Dict[str, Any]:
    """Get a financial period by ID."""
    period = await FinancialService.get_period(period_id)
    if period is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Financial period '{period_id}' not found",
        )
    return period


# ---------------------------------------------------------------------------
# Financial Statements
# ---------------------------------------------------------------------------


@router.post(
    "/financial/statements",
    response_model=Dict[str, Any],
    status_code=status.HTTP_201_CREATED,
    tags=["financial"],
)
async def create_financial_statement(
    data: FinancialStatementCreate,
) -> Dict[str, Any]:
    """Create a financial statement line item."""
    try:
        return await FinancialService.create_statement(data)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


@router.get(
    "/financial/statements",
    response_model=Dict[str, Any],
    tags=["financial"],
)
async def list_financial_statements(
    company_id: Optional[str] = Query(None, description="Filter by company ID"),
    period_id: Optional[str] = Query(None, description="Filter by period ID"),
    statement_type: Optional[str] = Query(
        None, description="'profit_and_loss', 'balance_sheet', or 'cash_flow'"
    ),
    skip: int = Query(0, ge=0, description="Records to skip"),
    limit: int = Query(100, ge=1, le=500, description="Max records"),
) -> Dict[str, Any]:
    """List financial statement line items with pagination and filtering."""
    return await FinancialService.list_statements(
        company_id=company_id,
        period_id=period_id,
        statement_type=statement_type,
        skip=skip,
        limit=limit,
    )


# ---------------------------------------------------------------------------
# Financial Metrics
# ---------------------------------------------------------------------------


@router.post(
    "/financial/metrics",
    response_model=Dict[str, Any],
    status_code=status.HTTP_201_CREATED,
    tags=["financial"],
)
async def create_financial_metric(data: FinancialMetricCreate) -> Dict[str, Any]:
    """Create a computed financial metric."""
    try:
        return await FinancialService.create_metric(data)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


@router.get(
    "/financial/metrics",
    response_model=Dict[str, Any],
    tags=["financial"],
)
async def list_financial_metrics(
    company_id: Optional[str] = Query(None, description="Filter by company ID"),
    period_id: Optional[str] = Query(None, description="Filter by period ID"),
    metric_name: Optional[str] = Query(None, description="Filter by metric name"),
    skip: int = Query(0, ge=0, description="Records to skip"),
    limit: int = Query(100, ge=1, le=500, description="Max records"),
) -> Dict[str, Any]:
    """List financial metrics with pagination and filtering."""
    return await FinancialService.list_metrics(
        company_id=company_id,
        period_id=period_id,
        metric_name=metric_name,
        skip=skip,
        limit=limit,
    )


@router.get(
    "/financial/metrics/{company_id}/{period_id}/{metric_name}",
    response_model=Dict[str, Any],
    tags=["financial"],
)
async def get_financial_metric(
    company_id: str, period_id: str, metric_name: str
) -> Dict[str, Any]:
    """Get a financial metric by company, period, and metric name."""
    metric = await FinancialService.get_metric(company_id, period_id, metric_name)
    if metric is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Metric '{metric_name}' not found for company '{company_id}' period '{period_id}'",
        )
    return metric
