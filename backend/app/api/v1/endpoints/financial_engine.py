"""Financial calculation engine API endpoints.

All calculations are deterministic — the LLM is never used for arithmetic.
Endpoints accept raw financial values and return calculation results with
formula, inputs, periods, units, validation status, and source references.
"""

from typing import Any, Dict, List, Optional

from fastapi import APIRouter, HTTPException, Query, status

from app.services.financial_engine import FinancialEngineService

router = APIRouter()


@router.post(
    "/financial/calculate/{metric_name}",
    response_model=Dict[str, Any],
    tags=["financial_engine"],
)
async def calculate_metric(
    metric_name: str,
    data: Dict[str, Any],
) -> Dict[str, Any]:
    """Calculate a single financial metric deterministically.

    Body should contain the raw financial values needed for the metric,
    plus optional "sector" and "industry" for bank vs industrial
    classification, and optional "source_refs".

    Example body for revenue_growth_yoy:
    {
        "current_revenue": 100000,
        "previous_revenue": 90000,
        "sector": "Energy",
        "industry": "Oil & Gas",
        "source_refs": ["annual_report_fy2024"]
    }
    """
    sector = data.pop("sector", None)
    industry = data.pop("industry", None)
    source_refs = data.pop("source_refs", None)

    result = FinancialEngineService.calculate_metric_only(
        metric_name=metric_name,
        financial_data=data,
        sector=sector,
        industry=industry,
        source_refs=source_refs,
    )

    if result is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unknown metric '{metric_name}' or insufficient data",
        )
    return result


@router.post(
    "/financial/calculate-all",
    response_model=List[Dict[str, Any]],
    tags=["financial_engine"],
)
async def calculate_all_metrics(
    data: Dict[str, Any],
) -> List[Dict[str, Any]]:
    """Calculate all applicable financial metrics for a company.

    Body should contain raw financial values plus optional "sector" and
    "industry" for bank vs industrial classification.

    Returns a list of calculation results, each with formula, inputs,
    periods, units, validation status, and source references.
    """
    sector = data.pop("sector", None)
    industry = data.pop("industry", None)
    source_refs = data.pop("source_refs", None)

    results = FinancialEngineService.calculate_metric_only.__wrapped__ if False else None
    # Use the service method directly
    from app.domain.financial.calculator import FinancialCalculator

    all_results = FinancialCalculator.calculate_all_metrics(
        data, sector=sector, industry=industry, source_refs=source_refs
    )
    return all_results


@router.post(
    "/financial/calculate-and-store/{company_id}/{period_id}/{metric_name}",
    response_model=Dict[str, Any],
    tags=["financial_engine"],
)
async def calculate_and_store_metric(
    company_id: str,
    period_id: str,
    metric_name: str,
    data: Dict[str, Any],
) -> Dict[str, Any]:
    """Calculate a metric and store it as a financial_metrics record.

    Body should contain raw financial values plus optional "sector" and
    "industry".
    """
    sector = data.pop("sector", None)
    industry = data.pop("industry", None)
    source_refs = data.pop("source_refs", None)

    result = await FinancialEngineService.calculate_metric_for_period(
        company_id=company_id,
        period_id=period_id,
        metric_name=metric_name,
        financial_data=data,
        sector=sector,
        industry=industry,
        source_refs=source_refs,
    )

    if result is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unknown metric '{metric_name}' or insufficient data",
        )
    return result


@router.post(
    "/financial/calculate-and-store-all/{company_id}/{period_id}",
    response_model=List[Dict[str, Any]],
    tags=["financial_engine"],
)
async def calculate_and_store_all_metrics(
    company_id: str,
    period_id: str,
    data: Dict[str, Any],
) -> List[Dict[str, Any]]:
    """Calculate and store all applicable metrics for a company/period.

    Body should contain raw financial values plus optional "sector" and
    "industry".
    """
    sector = data.pop("sector", None)
    industry = data.pop("industry", None)
    source_refs = data.pop("source_refs", None)

    results = await FinancialEngineService.calculate_all_metrics_for_period(
        company_id=company_id,
        period_id=period_id,
        financial_data=data,
        sector=sector,
        industry=industry,
        source_refs=source_refs,
    )
    return results


@router.get(
    "/financial/metrics/{company_id}/{period_id}",
    response_model=Dict[str, Any],
    tags=["financial_engine"],
)
async def list_stored_metrics(
    company_id: str,
    period_id: str,
    metric_name: Optional[str] = Query(
        None, description="Filter by metric name"
    ),
    skip: int = Query(0, ge=0, description="Records to skip"),
    limit: int = Query(100, ge=1, le=500, description="Max records"),
) -> Dict[str, Any]:
    """List stored financial metrics for a company/period."""
    from app.repositories.financial import (
        list_financial_metrics,
        count_financial_metrics,
    )

    metrics = await list_financial_metrics(
        company_id=company_id,
        period_id=period_id,
        metric_name=metric_name,
        skip=skip,
        limit=limit,
    )
    total = await count_financial_metrics(
        company_id=company_id, period_id=period_id, metric_name=metric_name
    )

    return {
        "items": [
            {
                "id": m.id,
                "company_id": m.company_id,
                "period_id": m.period_id,
                "metric_name": m.metric_name,
                "value": m.value,
                "unit": m.unit,
                "formula": m.formula,
                "input_values": m.input_values,
                "reporting_periods": m.reporting_periods,
                "validation_status": m.validation_status,
                "source": m.source,
            }
            for m in metrics
        ],
        "total": total,
        "page": skip // limit + 1 if limit else 1,
        "page_size": limit,
        "pages": (total + limit - 1) // limit if total else 0,
    }
