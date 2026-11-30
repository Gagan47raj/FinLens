"""Earnings intelligence API endpoints.

Provides earnings call processing, management guidance extraction,
guidance outcome tracking, and earnings summaries. All data is
source-attributed — never fabricated (Master Prompt §10, §F, §G).

Does NOT automatically label management as dishonest when guidance is
missed — considers context, changed circumstances, and conditional
statements.
"""

from typing import Any, Dict, List, Optional

from fastapi import APIRouter, HTTPException, Query, status
from pydantic import BaseModel

from app.schemas.earnings import (
    EarningsCallCreate,
    EarningsCallUpdate,
    EarningsCallProcessRequest,
    GuidanceOutcomeCreate,
    ManagementGuidanceCreate,
    ManagementGuidanceUpdate,
)
from app.services.earnings import EarningsService

router = APIRouter()


def _validate_object_id(oid_str: str, field_name: str = "id") -> str:
    """Validate that a string is a valid MongoDB ObjectId.

    Returns the string if valid, raises HTTPException(404) if not.
    """
    from bson import ObjectId
    try:
        ObjectId(oid_str)
        return oid_str
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Invalid {field_name}: '{oid_str}' is not a valid identifier",
        )


# ---------------------------------------------------------------------------
# Earnings Call Endpoints
# ---------------------------------------------------------------------------


@router.post(
    "/earnings/calls",
    response_model=Dict[str, Any],
    status_code=status.HTTP_201_CREATED,
    tags=["earnings"],
)
async def create_earnings_call(
    data: EarningsCallCreate,
) -> Dict[str, Any]:
    """Create an earnings call record."""
    try:
        return await EarningsService.create_earnings_call(data)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create earnings call: {exc}",
        )


@router.get(
    "/earnings/calls",
    response_model=Dict[str, Any],
    tags=["earnings"],
)
async def list_earnings_calls(
    company_id: Optional[str] = Query(None, description="Filter by company ID"),
    call_type: Optional[str] = Query(None, description="'quarterly' or 'annual'"),
    fiscal_year: Optional[int] = Query(None, description="Filter by fiscal year"),
    is_processed: Optional[bool] = Query(None, description="Filter by processing status"),
    skip: int = Query(0, ge=0, description="Records to skip"),
    limit: int = Query(50, ge=1, le=200, description="Max records"),
) -> Dict[str, Any]:
    """List earnings calls with pagination and filtering."""
    try:
        return await EarningsService.list_earnings_calls(
            company_id=company_id,
            call_type=call_type,
            fiscal_year=fiscal_year,
            is_processed=is_processed,
            skip=skip,
            limit=limit,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list earnings calls: {exc}",
        )


@router.get(
    "/earnings/calls/{call_id}",
    response_model=Dict[str, Any],
    tags=["earnings"],
)
async def get_earnings_call(call_id: str) -> Dict[str, Any]:
    """Get an earnings call by ID."""
    _validate_object_id(call_id, "call_id")
    call = await EarningsService.get_earnings_call(call_id)
    if call is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Earnings call '{call_id}' not found",
        )
    return call


@router.put(
    "/earnings/calls/{call_id}",
    response_model=Dict[str, Any],
    tags=["earnings"],
)
async def update_earnings_call(
    call_id: str,
    data: EarningsCallUpdate,
) -> Dict[str, Any]:
    """Update an earnings call record."""
    _validate_object_id(call_id, "call_id")
    try:
        updated = await EarningsService.update_earnings_call(call_id, data)
        if updated is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Earnings call '{call_id}' not found",
            )
        return updated
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update earnings call: {exc}",
        )


@router.post(
    "/earnings/calls/{call_id}/process",
    response_model=Dict[str, Any],
    tags=["earnings"],
)
async def process_earnings_call(
    call_id: str,
    request: EarningsCallProcessRequest,
) -> Dict[str, Any]:
    """Process an earnings call: extract guidance, generate summary.

    Uses rule-based extraction — does not use the LLM for arithmetic.
    All guidance statements are source-attributed.
    """
    _validate_object_id(call_id, "call_id")
    try:
        return await EarningsService.process_earnings_call(
            call_id=call_id,
            extract_guidance=request.extract_guidance,
            generate_summary=request.generate_summary,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Earnings call processing failed: {exc}",
        )


# ---------------------------------------------------------------------------
# Management Guidance Endpoints
# ---------------------------------------------------------------------------


@router.post(
    "/earnings/guidance",
    response_model=Dict[str, Any],
    status_code=status.HTTP_201_CREATED,
    tags=["earnings"],
)
async def create_management_guidance(
    data: ManagementGuidanceCreate,
) -> Dict[str, Any]:
    """Create a management guidance statement."""
    try:
        return await EarningsService.create_management_guidance(data)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create guidance: {exc}",
        )


@router.get(
    "/earnings/guidance",
    response_model=Dict[str, Any],
    tags=["earnings"],
)
async def list_management_guidance(
    company_id: Optional[str] = Query(None, description="Filter by company ID"),
    guidance_category: Optional[str] = Query(
        None, description="Filter by guidance category (revenue, margin, growth, etc.)"
    ),
    skip: int = Query(0, ge=0, description="Records to skip"),
    limit: int = Query(50, ge=1, le=200, description="Max records"),
) -> Dict[str, Any]:
    """List management guidance statements with pagination and filtering."""
    try:
        return await EarningsService.list_management_guidance(
            company_id=company_id,
            guidance_category=guidance_category,
            skip=skip,
            limit=limit,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list guidance: {exc}",
        )


@router.get(
    "/earnings/guidance/outcomes",
    response_model=Dict[str, Any],
    tags=["earnings"],
)
async def list_guidance_outcomes(
    company_id: Optional[str] = Query(None, description="Filter by company ID"),
    achievement_status: Optional[str] = Query(
        None,
        description="Filter by achievement status (achieved, missed, partially_achieved, pending, withdrawn, unverifiable)",
    ),
    skip: int = Query(0, ge=0, description="Records to skip"),
    limit: int = Query(50, ge=1, le=200, description="Max records"),
) -> Dict[str, Any]:
    """List guidance outcomes with pagination and filtering."""
    try:
        return await EarningsService.list_guidance_outcomes(
            company_id=company_id,
            achievement_status=achievement_status,
            skip=skip,
            limit=limit,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list guidance outcomes: {exc}",
        )


@router.get(
    "/earnings/guidance/{guidance_id}",
    response_model=Dict[str, Any],
    tags=["earnings"],
)
async def get_management_guidance(guidance_id: str) -> Dict[str, Any]:
    """Get a management guidance statement by ID."""
    _validate_object_id(guidance_id, "guidance_id")
    guidance = await EarningsService.get_management_guidance(guidance_id)
    if guidance is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Guidance '{guidance_id}' not found",
        )
    return guidance


@router.put(
    "/earnings/guidance/{guidance_id}",
    response_model=Dict[str, Any],
    tags=["earnings"],
)
async def update_management_guidance(
    guidance_id: str,
    data: ManagementGuidanceUpdate,
) -> Dict[str, Any]:
    """Update a management guidance statement."""
    _validate_object_id(guidance_id, "guidance_id")
    try:
        updated = await EarningsService.update_management_guidance(guidance_id, data)
        if updated is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Guidance '{guidance_id}' not found",
            )
        return updated
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update guidance: {exc}",
        )


@router.post(
    "/earnings/guidance/outcomes",
    response_model=Dict[str, Any],
    status_code=status.HTTP_201_CREATED,
    tags=["earnings"],
)
async def create_guidance_outcome(
    data: GuidanceOutcomeCreate,
) -> Dict[str, Any]:
    """Create a guidance outcome record.

    Records the actual outcome vs management guidance. Does NOT
    automatically label management as dishonest — considers context,
    changed circumstances, and conditional statements.
    """
    try:
        return await EarningsService.create_guidance_outcome(data)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create guidance outcome: {exc}",
        )


@router.get(
    "/earnings/guidance/outcomes/{outcome_id}",
    response_model=Dict[str, Any],
    tags=["earnings"],
)
async def get_guidance_outcome(outcome_id: str) -> Dict[str, Any]:
    """Get a guidance outcome by ID."""
    _validate_object_id(outcome_id, "outcome_id")
    outcome = await EarningsService.get_guidance_outcome(outcome_id)
    if outcome is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Guidance outcome '{outcome_id}' not found",
        )
    return outcome


@router.get(
    "/earnings/guidance-outcome/{guidance_id}",
    response_model=Dict[str, Any],
    tags=["earnings"],
)
async def get_guidance_outcome_by_guidance(
    guidance_id: str,
) -> Dict[str, Any]:
    """Get the outcome for a specific guidance statement."""
    _validate_object_id(guidance_id, "guidance_id")
    outcome = await EarningsService.get_guidance_outcome_by_guidance(guidance_id)
    if outcome is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No outcome found for guidance '{guidance_id}'",
        )
    return outcome


# ---------------------------------------------------------------------------
# Earnings Summary Endpoints
# ---------------------------------------------------------------------------


@router.get(
    "/earnings/summary/{company_id}/{fiscal_year}/{quarter}",
    response_model=Dict[str, Any],
    tags=["earnings"],
)
async def get_earnings_summary(
    company_id: str,
    fiscal_year: int,
    quarter: int,
) -> Dict[str, Any]:
    """Get earnings summary for a company period.

    Returns key figures extracted from the transcript using rule-based
    pattern matching. Clearly distinguished from verified financial
    statement data.
    """
    from app.repositories.earnings import EARNINGS_CALLS_COLLECTION
    from app.database import get_database
    from bson import ObjectId

    db = get_database()
    collection = db[EARNINGS_CALLS_COLLECTION]

    call = await collection.find_one(
        {
            "company_id": company_id,
            "fiscal_year": fiscal_year,
            "quarter": quarter,
        }
    )

    if call is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No earnings call found for {company_id} FY{fiscal_year} Q{quarter}",
        )

    transcript_text = call.get("transcript_text", "")
    metadata = call.get("metadata", {})

    summary = {
        "company_id": company_id,
        "fiscal_year": fiscal_year,
        "quarter": quarter,
        "call_id": str(call["_id"]),
        "transcript_available": bool(transcript_text),
        "summary": metadata.get("summary", {}),
        "guidance_extracted": len(
            call.get("metadata", {}).get("guidance_extracted", [])
        ),
        "data_quality": "rule_based_extraction",
        "interpretation_caveat": (
            "This summary is generated from rule-based pattern matching "
            "of the transcript. It should be verified against the original "
            "document. Figures are not independently verified and should "
            "not be treated as factual financial data."
        ),
    }

    return summary
