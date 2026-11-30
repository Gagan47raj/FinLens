"""Financial risk scanner API endpoints.

Provides risk signal detection and stock screening. All risk detection is
rule-based and deterministic — never LLM-based. Risk signals are potential
indicators, not fraud determinations (Master Prompt §H).

Natural language screening converts to a validated DSL — no arbitrary
database queries (Master Prompt §J).
"""

from typing import Any, Dict, List, Optional

from fastapi import APIRouter, HTTPException, Query, status
from pydantic import BaseModel

from app.domain.risk.models import (
    RiskSignalSeverity,
    RiskSignalStatus,
    ScreeningOperator,
    ScreeningRule,
    ScreeningRuleType,
    ScreeningSpecification,
)
from app.repositories import risk as risk_repo
from app.services.risk import RiskService

router = APIRouter()


# ---------------------------------------------------------------------------
# Risk Signal Endpoints
# ---------------------------------------------------------------------------


@router.post(
    "/risk/detect",
    response_model=Dict[str, Any],
    status_code=status.HTTP_201_CREATED,
    tags=["risk"],
)
async def detect_risk_signals(
    company_id: str,
    ticker: str,
    financial_data: Dict[str, Any],
    sector: Optional[str] = None,
    source: str = "risk_engine",
) -> Dict[str, Any]:
    """Run financial risk detection for a company.

    Runs all applicable red flag rules against the provided financial data.
    All detection is deterministic and rule-based.
    """
    try:
        signals = await RiskService.detect_risk_signals(
            company_id=company_id,
            ticker=ticker,
            financial_data=financial_data,
            sector=sector,
            source=source,
        )
        return {
            "company_id": company_id,
            "ticker": ticker,
            "signals_detected": len(signals),
            "signals": signals,
        }
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Risk detection failed: {exc}",
        )


@router.get(
    "/risk/signals",
    response_model=Dict[str, Any],
    tags=["risk"],
)
async def list_risk_signals(
    company_id: Optional[str] = Query(None, description="Filter by company ID"),
    ticker: Optional[str] = Query(None, description="Filter by ticker"),
    signal_name: Optional[str] = Query(None, description="Filter by signal name"),
    severity: Optional[str] = Query(
        None,
        description="Filter by severity (low, medium, high, critical)",
    ),
    status: Optional[str] = Query(
        None,
        description="Filter by status (active, resolved, dismissed, under_review)",
    ),
    skip: int = Query(0, ge=0, description="Records to skip"),
    limit: int = Query(50, ge=1, le=200, description="Max records"),
) -> Dict[str, Any]:
    """List risk signals with pagination and filtering."""
    try:
        signals = await risk_repo.list_risk_signals(
            company_id=company_id,
            ticker=ticker,
            signal_name=signal_name,
            severity=severity,
            status=status,
            skip=skip,
            limit=limit,
        )
        total = await risk_repo.count_risk_signals(
            company_id=company_id,
            ticker=ticker,
            signal_name=signal_name,
            severity=severity,
            status=status,
        )
        pages = (total + limit - 1) // limit if total else 0
        return {
            "items": [
                {
                    "id": s.id,
                    "company_id": s.company_id,
                    "ticker": s.ticker,
                    "signal_name": s.signal_name,
                    "severity": s.severity,
                    "rule": s.rule,
                    "rule_type": s.rule_type,
                    "supporting_data": s.supporting_data,
                    "source": s.source,
                    "confidence": s.confidence,
                    "status": s.status,
                    "detection_date": s.detection_date.isoformat()
                    if s.detection_date
                    else None,
                    "explanation": s.explanation,
                }
                for s in signals
            ],
            "total": total,
            "page": skip // limit + 1 if limit else 1,
            "page_size": limit,
            "pages": pages,
        }
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list risk signals: {exc}",
        )


@router.get(
    "/risk/signals/{signal_id}",
    response_model=Dict[str, Any],
    tags=["risk"],
)
async def get_risk_signal(signal_id: str) -> Dict[str, Any]:
    """Get a risk signal by ID."""
    signal = await risk_repo.get_risk_signal(signal_id)
    if signal is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Risk signal '{signal_id}' not found",
        )
    return {
        "id": signal.id,
        "company_id": signal.company_id,
        "ticker": signal.ticker,
        "signal_name": signal.signal_name,
        "severity": signal.severity,
        "rule": signal.rule,
        "rule_type": signal.rule_type,
        "supporting_data": signal.supporting_data,
        "source": signal.source,
        "confidence": signal.confidence,
        "status": signal.status,
        "explanation": signal.explanation,
        "detection_date": signal.detection_date.isoformat()
        if signal.detection_date
        else None,
    }


# ---------------------------------------------------------------------------
# Screening DSL Endpoints
# ---------------------------------------------------------------------------


class ScreeningRuleRequest(BaseModel):
    """Request body for a single screening rule."""

    rule_type: str
    operator: str
    metric_name: Optional[str] = None
    threshold_value: Optional[float] = None
    threshold_unit: Optional[str] = None
    period: Optional[str] = None
    periods_back: Optional[int] = None
    sector: Optional[str] = None
    industry: Optional[str] = None
    tickers: Optional[List[str]] = None
    sub_rules: Optional[List["ScreeningRuleRequest"]] = None
    compound_operator: Optional[str] = None
    is_negated: bool = False
    description: Optional[str] = None


ScreeningRuleRequest.model_rebuild()


class ScreeningSpecRequest(BaseModel):
    """Request body for a screening specification."""

    name: Optional[str] = None
    description: Optional[str] = None
    rules: List[ScreeningRuleRequest]
    compound_operator: str = "AND"
    limit: int = 50
    offset: int = 0


class ScreeningResultResponse(BaseModel):
    """Response body for screening results."""

    company_id: str
    ticker: str
    company_name: str
    sector: Optional[str] = None
    industry: Optional[str] = None
    matched_rules: List[str]
    rule_details: Dict[str, Any]
    metric_values: Dict[str, Any]
    match_score: float


@router.post(
    "/screening/validate",
    response_model=Dict[str, Any],
    tags=["screening"],
)
async def validate_screening_spec(
    request: ScreeningSpecRequest,
) -> Dict[str, Any]:
    """Validate a screening specification without executing it.

    Returns validation errors if any. All rules are validated before
    execution — no arbitrary database queries.
    """
    try:
        # Convert request to domain model
        rules = []
        for r in request.rules:
            rules.append(ScreeningRule(
                rule_type=r.rule_type,
                operator=r.operator,
                metric_name=r.metric_name,
                threshold_value=r.threshold_value,
                threshold_unit=r.threshold_unit,
                period=r.period,
                periods_back=r.periods_back,
                sector=r.sector,
                industry=r.industry,
                tickers=r.tickers,
                compound_operator=r.compound_operator,
                is_negated=r.is_negated,
                description=r.description,
            ))

        spec = ScreeningSpecification(
            name=request.name,
            description=request.description,
            rules=rules,
            compound_operator=request.compound_operator,
            limit=request.limit,
            offset=request.offset,
        )

        errors = RiskService.validate_screening_spec(spec)
        return {
            "valid": len(errors) == 0,
            "errors": errors,
            "rule_count": len(rules),
        }
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Validation failed: {exc}",
        )


@router.post(
    "/screening/run",
    response_model=Dict[str, Any],
    tags=["screening"],
)
async def run_screening(
    request: ScreeningSpecRequest,
    companies_data: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """Run a screening specification against company data.

    If companies_data is not provided, uses all companies with available
    financial metric data. Returns matching companies with matched rules
    and metric values.
    """
    try:
        # Build domain spec
        rules = []
        for r in request.rules:
            rules.append(ScreeningRule(
                rule_type=r.rule_type,
                operator=r.operator,
                metric_name=r.metric_name,
                threshold_value=r.threshold_value,
                threshold_unit=r.threshold_unit,
                period=r.period,
                periods_back=r.periods_back,
                sector=r.sector,
                industry=r.industry,
                tickers=r.tickers,
                compound_operator=r.compound_operator,
                is_negated=r.is_negated,
                description=r.description,
            ))

        spec = ScreeningSpecification(
            name=request.name,
            description=request.description,
            rules=rules,
            compound_operator=request.compound_operator,
            limit=request.limit,
            offset=request.offset,
        )

        # Validate
        errors = RiskService.validate_screening_spec(spec)
        if errors:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid screening specification: {', '.join(errors)}",
            )

        # Use provided data or fetch from financial_metrics
        if companies_data is None:
            companies_data = await _get_all_companies_data()

        results = await RiskService.run_screening(spec, companies_data)

        return {
            "spec_name": request.name,
            "total_companies_evaluated": len(companies_data),
            "matching_companies": len(results),
            "results": [r.to_dict() for r in results],
        }
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Screening failed: {exc}",
        )


@router.get(
    "/screening/rules",
    response_model=Dict[str, Any],
    tags=["screening"],
)
async def list_screening_rules(
    rule_type: Optional[str] = Query(
        None, description="Filter by rule type"
    ),
    skip: int = Query(0, ge=0, description="Records to skip"),
    limit: int = Query(100, ge=1, le=500, description="Max records"),
) -> Dict[str, Any]:
    """List available screening rules."""
    try:
        rules = await risk_repo.list_screening_rules(
            rule_type=rule_type, skip=skip, limit=limit
        )
        return {
            "rules": [r.to_dict() for r in rules],
            "count": len(rules),
        }
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list screening rules: {exc}",
        )


@router.get(
    "/screening/operators",
    response_model=Dict[str, Any],
    tags=["screening"],
)
async def list_screening_operators() -> Dict[str, Any]:
    """List all available screening operators and rule types."""
    return {
        "operators": [
            {"value": ScreeningOperator.GT, "label": "Greater than"},
            {"value": ScreeningOperator.LT, "label": "Less than"},
            {"value": ScreeningOperator.GTE, "label": "Greater than or equal"},
            {"value": ScreeningOperator.LTE, "label": "Less than or equal"},
            {"value": ScreeningOperator.EQ, "label": "Equal"},
            {"value": ScreeningOperator.NE, "label": "Not equal"},
            {"value": ScreeningOperator.CONTAINS, "label": "Contains"},
            {"value": ScreeningOperator.IN, "label": "In list"},
            {"value": ScreeningOperator.NOT_IN, "label": "Not in list"},
            {"value": ScreeningOperator.TREND_UP, "label": "Trending up"},
            {"value": ScreeningOperator.TREND_DOWN, "label": "Trending down"},
        ],
        "rule_types": [
            {"value": ScreeningRuleType.COMPARISON, "label": "Comparison"},
            {"value": ScreeningRuleType.TREND, "label": "Trend"},
            {"value": ScreeningRuleType.CROSS_METRIC, "label": "Cross-metric"},
            {"value": ScreeningRuleType.SECTOR, "label": "Sector"},
            {"value": ScreeningRuleType.COMPOUND, "label": "Compound (AND/OR)"},
        ],
        "compound_operators": [
            {"value": "AND", "label": "AND"},
            {"value": "OR", "label": "OR"},
        ],
    }


# ---------------------------------------------------------------------------
# Helper
# ---------------------------------------------------------------------------


async def _get_all_companies_data() -> List[Dict[str, Any]]:
    """Fetch all companies with their latest financial metric data.

    Used when screening without providing explicit company data.
    """
    from app.repositories.company import list_companies as list_companies_repo
    from app.repositories.financial import list_financial_metrics

    companies = await list_companies_repo(limit=1000)
    results: List[Dict[str, Any]] = []

    for c in companies:
        company_data: Dict[str, Any] = {
            "company_id": c.id,
            "ticker": c.ticker,
            "company_name": c.name,
            "sector": c.sector,
            "industry": c.industry,
        }

        # Get latest metrics for each metric name
        metrics = await list_financial_metrics(
            company_id=c.id,
            limit=100,
        )
        for m in metrics:
            if m.metric_name:
                company_data[m.metric_name] = m.value

        results.append(company_data)

    return results
