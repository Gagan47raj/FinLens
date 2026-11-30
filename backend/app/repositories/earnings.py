"""Earnings intelligence repositories.

Handles all database operations for earnings_calls, management_guidance,
and guidance_outcomes collections.
"""

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from app.database import get_database
from app.domain.earnings.models import (
    EarningsCall,
    GuidanceOutcome,
    GuidanceStatus,
    ManagementGuidance,
)

EARNINGS_CALLS_COLLECTION = "earnings_calls"
MANAGEMENT_GUIDANCE_COLLECTION = "management_guidance"
GUIDANCE_OUTCOMES_COLLECTION = "guidance_outcomes"


# ---------------------------------------------------------------------------
# Earnings Call Repository
# ---------------------------------------------------------------------------


async def _to_earnings_call(raw: Dict[str, Any]) -> EarningsCall:
    return EarningsCall(
        id=str(raw["_id"]),
        company_id=raw.get("company_id"),
        ticker=raw.get("ticker"),
        call_type=raw.get("call_type", "quarterly"),
        fiscal_year=raw.get("fiscal_year"),
        quarter=raw.get("quarter"),
        call_date=raw.get("call_date"),
        transcript_url=raw.get("transcript_url"),
        transcript_text=raw.get("transcript_text"),
        transcript_source=raw.get("transcript_source"),
        is_processed=raw.get("is_processed", False),
        processing_status=raw.get("processing_status", "pending"),
        processing_error=raw.get("processing_error"),
        metadata=raw.get("metadata", {}),
        created_at=raw.get("created_at"),
        updated_at=raw.get("updated_at"),
    )


async def create_earnings_call(call_data: Dict[str, Any]) -> EarningsCall:
    db = get_database()
    collection = db[EARNINGS_CALLS_COLLECTION]
    now = datetime.now(timezone.utc)
    call_data.setdefault("created_at", now)
    call_data.setdefault("updated_at", now)
    result = await collection.insert_one(call_data)
    created = await collection.find_one({"_id": result.inserted_id})
    if created is None:
        raise RuntimeError("Failed to retrieve created earnings call")
    return await _to_earnings_call(created)


async def get_earnings_call(call_id: str) -> Optional[EarningsCall]:
    from bson import ObjectId

    db = get_database()
    collection = db[EARNINGS_CALLS_COLLECTION]
    raw = await collection.find_one({"_id": ObjectId(call_id)})
    if raw is None:
        return None
    return await _to_earnings_call(raw)


async def get_earnings_call_by_company_period(
    company_id: str, fiscal_year: int, quarter: Optional[int] = None
) -> Optional[EarningsCall]:
    from bson import ObjectId

    db = get_database()
    collection = db[EARNINGS_CALLS_COLLECTION]
    filter_query: Dict[str, Any] = {
        "company_id": company_id,
        "fiscal_year": fiscal_year,
    }
    if quarter is not None:
        filter_query["quarter"] = quarter
    raw = await collection.find_one(filter_query)
    if raw is None:
        return None
    return await _to_earnings_call(raw)


async def list_earnings_calls(
    company_id: Optional[str] = None,
    call_type: Optional[str] = None,
    fiscal_year: Optional[int] = None,
    is_processed: Optional[bool] = None,
    skip: int = 0,
    limit: int = 50,
) -> List[EarningsCall]:
    db = get_database()
    collection = db[EARNINGS_CALLS_COLLECTION]
    filter_query: Dict[str, Any] = {}
    if company_id:
        filter_query["company_id"] = company_id
    if call_type:
        filter_query["call_type"] = call_type
    if fiscal_year is not None:
        filter_query["fiscal_year"] = fiscal_year
    if is_processed is not None:
        filter_query["is_processed"] = is_processed
    cursor = (
        collection.find(filter_query)
        .skip(skip)
        .limit(limit)
        .sort("call_date", -1)
    )
    calls: List[EarningsCall] = []
    async for raw in cursor:
        calls.append(await _to_earnings_call(raw))
    return calls


async def count_earnings_calls(
    company_id: Optional[str] = None,
    call_type: Optional[str] = None,
    fiscal_year: Optional[int] = None,
    is_processed: Optional[bool] = None,
) -> int:
    db = get_database()
    collection = db[EARNINGS_CALLS_COLLECTION]
    filter_query: Dict[str, Any] = {}
    if company_id:
        filter_query["company_id"] = company_id
    if call_type:
        filter_query["call_type"] = call_type
    if fiscal_year is not None:
        filter_query["fiscal_year"] = fiscal_year
    if is_processed is not None:
        filter_query["is_processed"] = is_processed
    return await collection.count_documents(filter_query)


async def update_earnings_call(
    call_id: str, update_data: Dict[str, Any]
) -> Optional[EarningsCall]:
    from bson import ObjectId

    db = get_database()
    collection = db[EARNINGS_CALLS_COLLECTION]
    update = {k: v for k, v in update_data.items() if v is not None}
    if not update:
        return await get_earnings_call(call_id)
    update["updated_at"] = datetime.now(timezone.utc)
    await collection.update_one({"_id": ObjectId(call_id)}, {"$set": update})
    return await get_earnings_call(call_id)


# ---------------------------------------------------------------------------
# Management Guidance Repository
# ---------------------------------------------------------------------------


async def _to_guidance(raw: Dict[str, Any]) -> ManagementGuidance:
    return ManagementGuidance(
        id=str(raw["_id"]),
        earnings_call_id=raw.get("earnings_call_id"),
        company_id=raw.get("company_id"),
        ticker=raw.get("ticker"),
        guidance_category=raw.get("guidance_category", ""),
        statement_text=raw.get("statement_text", ""),
        statement_date=raw.get("statement_date"),
        expected_value=raw.get("expected_value"),
        expected_value_unit=raw.get("expected_value_unit"),
        target_period=raw.get("target_period"),
        conditions=raw.get("conditions"),
        is_explicit_numerical=raw.get("is_explicit_numerical", False),
        is_conditional=raw.get("is_conditional", False),
        is_aspirational=raw.get("is_aspirational", False),
        source_document=raw.get("source_document"),
        source_page=raw.get("source_page"),
        metadata=raw.get("metadata", {}),
        created_at=raw.get("created_at"),
        updated_at=raw.get("updated_at"),
    )


async def create_management_guidance(
    guidance_data: Dict[str, Any],
) -> ManagementGuidance:
    db = get_database()
    collection = db[MANAGEMENT_GUIDANCE_COLLECTION]
    now = datetime.now(timezone.utc)
    guidance_data.setdefault("created_at", now)
    guidance_data.setdefault("updated_at", now)
    result = await collection.insert_one(guidance_data)
    created = await collection.find_one({"_id": result.inserted_id})
    if created is None:
        raise RuntimeError("Failed to retrieve created guidance")
    return await _to_guidance(created)


async def get_management_guidance(guidance_id: str) -> Optional[ManagementGuidance]:
    from bson import ObjectId

    db = get_database()
    collection = db[MANAGEMENT_GUIDANCE_COLLECTION]
    raw = await collection.find_one({"_id": ObjectId(guidance_id)})
    if raw is None:
        return None
    return await _to_guidance(raw)


async def list_management_guidance(
    company_id: Optional[str] = None,
    guidance_category: Optional[str] = None,
    achievement_status: Optional[str] = None,
    skip: int = 0,
    limit: int = 50,
) -> List[ManagementGuidance]:
    db = get_database()
    collection = db[MANAGEMENT_GUIDANCE_COLLECTION]
    filter_query: Dict[str, Any] = {}
    if company_id:
        filter_query["company_id"] = company_id
    if guidance_category:
        filter_query["guidance_category"] = guidance_category
    cursor = (
        collection.find(filter_query)
        .skip(skip)
        .limit(limit)
        .sort("statement_date", -1)
    )
    guidance_list: List[ManagementGuidance] = []
    async for raw in cursor:
        guidance_list.append(await _to_guidance(raw))
    return guidance_list


async def count_management_guidance(
    company_id: Optional[str] = None,
    guidance_category: Optional[str] = None,
) -> int:
    db = get_database()
    collection = db[MANAGEMENT_GUIDANCE_COLLECTION]
    filter_query: Dict[str, Any] = {}
    if company_id:
        filter_query["company_id"] = company_id
    if guidance_category:
        filter_query["guidance_category"] = guidance_category
    return await collection.count_documents(filter_query)


# ---------------------------------------------------------------------------
# Guidance Outcome Repository
# ---------------------------------------------------------------------------


async def _to_outcome(raw: Dict[str, Any]) -> GuidanceOutcome:
    return GuidanceOutcome(
        id=str(raw["_id"]),
        guidance_id=raw.get("guidance_id"),
        company_id=raw.get("company_id"),
        ticker=raw.get("ticker"),
        actual_value=raw.get("actual_value"),
        actual_value_unit=raw.get("actual_value_unit"),
        actual_period=raw.get("actual_period"),
        outcome_date=raw.get("outcome_date"),
        achievement_status=raw.get(
            "achievement_status", GuidanceStatus.PENDING
        ),
        achievement_explanation=raw.get("achievement_explanation"),
        context_notes=raw.get("context_notes"),
        data_source=raw.get("data_source"),
        metadata=raw.get("metadata", {}),
        created_at=raw.get("created_at"),
        updated_at=raw.get("updated_at"),
    )


async def create_guidance_outcome(
    outcome_data: Dict[str, Any],
) -> GuidanceOutcome:
    db = get_database()
    collection = db[GUIDANCE_OUTCOMES_COLLECTION]
    now = datetime.now(timezone.utc)
    outcome_data.setdefault("created_at", now)
    outcome_data.setdefault("updated_at", now)
    result = await collection.insert_one(outcome_data)
    created = await collection.find_one({"_id": result.inserted_id})
    if created is None:
        raise RuntimeError("Failed to retrieve created guidance outcome")
    return await _to_outcome(created)


async def get_guidance_outcome(outcome_id: str) -> Optional[GuidanceOutcome]:
    from bson import ObjectId

    db = get_database()
    collection = db[GUIDANCE_OUTCOMES_COLLECTION]
    raw = await collection.find_one({"_id": ObjectId(outcome_id)})
    if raw is None:
        return None
    return await _to_outcome(raw)


async def get_guidance_outcome_by_guidance(
    guidance_id: str,
) -> Optional[GuidanceOutcome]:
    db = get_database()
    collection = db[GUIDANCE_OUTCOMES_COLLECTION]
    raw = await collection.find_one({"guidance_id": guidance_id})
    if raw is None:
        return None
    return await _to_outcome(raw)


async def list_guidance_outcomes(
    company_id: Optional[str] = None,
    achievement_status: Optional[str] = None,
    skip: int = 0,
    limit: int = 50,
) -> List[GuidanceOutcome]:
    db = get_database()
    collection = db[GUIDANCE_OUTCOMES_COLLECTION]
    filter_query: Dict[str, Any] = {}
    if company_id:
        filter_query["company_id"] = company_id
    if achievement_status:
        filter_query["achievement_status"] = achievement_status
    cursor = (
        collection.find(filter_query)
        .skip(skip)
        .limit(limit)
        .sort("outcome_date", -1)
    )
    outcomes: List[GuidanceOutcome] = []
    async for raw in cursor:
        outcomes.append(await _to_outcome(raw))
    return outcomes


async def count_guidance_outcomes(
    company_id: Optional[str] = None,
    achievement_status: Optional[str] = None,
) -> int:
    db = get_database()
    collection = db[GUIDANCE_OUTCOMES_COLLECTION]
    filter_query: Dict[str, Any] = {}
    if company_id:
        filter_query["company_id"] = company_id
    if achievement_status:
        filter_query["achievement_status"] = achievement_status
    return await collection.count_documents(filter_query)


# ---------------------------------------------------------------------------
# Index creation
# ---------------------------------------------------------------------------


async def ensure_earnings_indexes() -> None:
    """Create indexes for earnings collections (idempotent)."""
    db = get_database()

    # earnings_calls indexes
    await db[EARNINGS_CALLS_COLLECTION].create_index(
        [("company_id", 1), ("fiscal_year", 1), ("quarter", 1)],
        name="company_fy_quarter",
    )
    await db[EARNINGS_CALLS_COLLECTION].create_index(
        [("ticker", 1)], name="ticker_index"
    )
    await db[EARNINGS_CALLS_COLLECTION].create_index(
        [("call_date", -1)], name="call_date_desc"
    )
    await db[EARNINGS_CALLS_COLLECTION].create_index(
        [("is_processed", 1)], name="is_processed_index"
    )

    # management_guidance indexes
    await db[MANAGEMENT_GUIDANCE_COLLECTION].create_index(
        [("company_id", 1), ("guidance_category", 1)],
        name="company_category",
    )
    await db[MANAGEMENT_GUIDANCE_COLLECTION].create_index(
        [("ticker", 1)], name="guidance_ticker_index"
    )
    await db[MANAGEMENT_GUIDANCE_COLLECTION].create_index(
        [("statement_date", -1)], name="statement_date_desc"
    )
    await db[MANAGEMENT_GUIDANCE_COLLECTION].create_index(
        [("earnings_call_id", 1)], name="earnings_call_id_index"
    )

    # guidance_outcomes indexes
    await db[GUIDANCE_OUTCOMES_COLLECTION].create_index(
        [("guidance_id", 1)], unique=True, name="guidance_id_unique"
    )
    await db[GUIDANCE_OUTCOMES_COLLECTION].create_index(
        [("company_id", 1), ("achievement_status", 1)],
        name="company_status",
    )
    await db[GUIDANCE_OUTCOMES_COLLECTION].create_index(
        [("ticker", 1)], name="outcome_ticker_index"
    )
    await db[GUIDANCE_OUTCOMES_COLLECTION].create_index(
        [("outcome_date", -1)], name="outcome_date_desc"
    )
