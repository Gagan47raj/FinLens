"""Financial risk repositories.

Handles all database operations for risk_signals, screening_rules,
screening_specifications, and screening_results collections.
"""

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from app.database import get_database
from app.domain.risk.models import (
    RiskSignal,
    RiskSignalSeverity,
    RiskSignalStatus,
    ScreeningRule,
    ScreeningRuleType,
    ScreeningOperator,
    ScreeningSpecification,
    ScreeningResult,
)

RISK_SIGNALS_COLLECTION = "risk_signals"
SCREENING_RULES_COLLECTION = "screening_rules"
SCREENING_SPECS_COLLECTION = "screening_specifications"
SCREENING_RESULTS_COLLECTION = "screening_results"


# ---------------------------------------------------------------------------
# Risk Signal Repository
# ---------------------------------------------------------------------------


async def _to_risk_signal(raw: Dict[str, Any]) -> RiskSignal:
    return RiskSignal(
        id=str(raw["_id"]),
        company_id=raw.get("company_id"),
        ticker=raw.get("ticker"),
        signal_name=raw.get("signal_name", ""),
        severity=raw.get("severity", RiskSignalSeverity.MEDIUM),
        detection_date=raw.get("detection_date"),
        rule=raw.get("rule", ""),
        rule_type=raw.get("rule_type", ""),
        supporting_data=raw.get("supporting_data", {}),
        source=raw.get("source", ""),
        source_document_id=raw.get("source_document_id"),
        confidence=raw.get("confidence", 0.5),
        confidence_explanation=raw.get("confidence_explanation"),
        status=raw.get("status", RiskSignalStatus.ACTIVE),
        historical_status=raw.get("historical_status"),
        explanation=raw.get("explanation"),
        metadata=raw.get("metadata", {}),
        created_at=raw.get("created_at"),
        updated_at=raw.get("updated_at"),
    )


async def create_risk_signal(signal_data: Dict[str, Any]) -> RiskSignal:
    db = get_database()
    collection = db[RISK_SIGNALS_COLLECTION]
    now = datetime.now(timezone.utc)
    signal_data.setdefault("created_at", now)
    signal_data.setdefault("updated_at", now)
    result = await collection.insert_one(signal_data)
    created = await collection.find_one({"_id": result.inserted_id})
    if created is None:
        raise RuntimeError("Failed to retrieve created risk signal")
    return await _to_risk_signal(created)


async def get_risk_signal(signal_id: str) -> Optional[RiskSignal]:
    from bson import ObjectId

    db = get_database()
    collection = db[RISK_SIGNALS_COLLECTION]
    raw = await collection.find_one({"_id": ObjectId(signal_id)})
    if raw is None:
        return None
    return await _to_risk_signal(raw)


async def list_risk_signals(
    company_id: Optional[str] = None,
    ticker: Optional[str] = None,
    signal_name: Optional[str] = None,
    severity: Optional[str] = None,
    status: Optional[str] = None,
    skip: int = 0,
    limit: int = 50,
) -> List[RiskSignal]:
    db = get_database()
    collection = db[RISK_SIGNALS_COLLECTION]
    filter_query: Dict[str, Any] = {}
    if company_id:
        filter_query["company_id"] = company_id
    if ticker:
        filter_query["ticker"] = ticker.upper()
    if signal_name:
        filter_query["signal_name"] = signal_name
    if severity:
        filter_query["severity"] = severity
    if status:
        filter_query["status"] = status
    cursor = (
        collection.find(filter_query)
        .skip(skip)
        .limit(limit)
        .sort("detection_date", -1)
    )
    signals: List[RiskSignal] = []
    async for raw in cursor:
        signals.append(await _to_risk_signal(raw))
    return signals


async def count_risk_signals(
    company_id: Optional[str] = None,
    ticker: Optional[str] = None,
    signal_name: Optional[str] = None,
    severity: Optional[str] = None,
    status: Optional[str] = None,
) -> int:
    db = get_database()
    collection = db[RISK_SIGNALS_COLLECTION]
    filter_query: Dict[str, Any] = {}
    if company_id:
        filter_query["company_id"] = company_id
    if ticker:
        filter_query["ticker"] = ticker.upper()
    if signal_name:
        filter_query["signal_name"] = signal_name
    if severity:
        filter_query["severity"] = severity
    if status:
        filter_query["status"] = status
    return await collection.count_documents(filter_query)


async def update_risk_signal(
    signal_id: str, update_data: Dict[str, Any]
) -> Optional[RiskSignal]:
    from bson import ObjectId

    db = get_database()
    collection = db[RISK_SIGNALS_COLLECTION]
    update = {k: v for k, v in update_data.items() if v is not None}
    if not update:
        return await get_risk_signal(signal_id)
    update["updated_at"] = datetime.now(timezone.utc)
    await collection.update_one({"_id": ObjectId(signal_id)}, {"$set": update})
    return await get_risk_signal(signal_id)


# ---------------------------------------------------------------------------
# Screening Rule Repository
# ---------------------------------------------------------------------------


async def _to_screening_rule(raw: Dict[str, Any]) -> ScreeningRule:
    sub_rules = []
    for sr in raw.get("sub_rules", []):
        sub_rules.append(await _to_screening_rule(sr))
    return ScreeningRule(
        id=str(raw["_id"]),
        rule_type=raw.get("rule_type", ScreeningRuleType.COMPARISON),
        operator=raw.get("operator", ScreeningOperator.GT),
        metric_name=raw.get("metric_name", ""),
        threshold_value=raw.get("threshold_value"),
        threshold_unit=raw.get("threshold_unit"),
        period=raw.get("period"),
        periods_back=raw.get("periods_back"),
        sector=raw.get("sector"),
        industry=raw.get("industry"),
        tickers=raw.get("tickers"),
        sub_rules=sub_rules,
        compound_operator=raw.get("compound_operator"),
        is_negated=raw.get("is_negated", False),
        description=raw.get("description"),
        created_at=raw.get("created_at"),
        updated_at=raw.get("updated_at"),
    )


async def create_screening_rule(rule_data: Dict[str, Any]) -> ScreeningRule:
    db = get_database()
    collection = db[SCREENING_RULES_COLLECTION]
    now = datetime.now(timezone.utc)
    rule_data.setdefault("created_at", now)
    rule_data.setdefault("updated_at", now)
    result = await collection.insert_one(rule_data)
    created = await collection.find_one({"_id": result.inserted_id})
    if created is None:
        raise RuntimeError("Failed to retrieve created screening rule")
    return await _to_screening_rule(created)


async def list_screening_rules(
    rule_type: Optional[str] = None,
    skip: int = 0,
    limit: int = 100,
) -> List[ScreeningRule]:
    db = get_database()
    collection = db[SCREENING_RULES_COLLECTION]
    filter_query: Dict[str, Any] = {}
    if rule_type:
        filter_query["rule_type"] = rule_type
    cursor = collection.find(filter_query).skip(skip).limit(limit)
    rules: List[ScreeningRule] = []
    async for raw in cursor:
        rules.append(await _to_screening_rule(raw))
    return rules


# ---------------------------------------------------------------------------
# Screening Specification Repository
# ---------------------------------------------------------------------------


async def _to_screening_spec(raw: Dict[str, Any]) -> ScreeningSpecification:
    rules = []
    for sr in raw.get("rules", []):
        rules.append(await _to_screening_rule(sr))
    return ScreeningSpecification(
        id=str(raw["_id"]),
        name=raw.get("name"),
        description=raw.get("description"),
        rules=rules,
        compound_operator=raw.get("compound_operator", "AND"),
        limit=raw.get("limit", 50),
        offset=raw.get("offset", 0),
        created_at=raw.get("created_at"),
        updated_at=raw.get("updated_at"),
    )


async def create_screening_spec(spec_data: Dict[str, Any]) -> ScreeningSpecification:
    db = get_database()
    collection = db[SCREENING_SPECS_COLLECTION]
    now = datetime.now(timezone.utc)
    spec_data.setdefault("created_at", now)
    spec_data.setdefault("updated_at", now)
    result = await collection.insert_one(spec_data)
    created = await collection.find_one({"_id": result.inserted_id})
    if created is None:
        raise RuntimeError("Failed to retrieve created screening spec")
    return await _to_screening_spec(created)


async def get_screening_spec(spec_id: str) -> Optional[ScreeningSpecification]:
    from bson import ObjectId

    db = get_database()
    collection = db[SCREENING_SPECS_COLLECTION]
    raw = await collection.find_one({"_id": ObjectId(spec_id)})
    if raw is None:
        return None
    return await _to_screening_spec(raw)


async def list_screening_specs(
    skip: int = 0, limit: int = 50
) -> List[ScreeningSpecification]:
    db = get_database()
    collection = db[SCREENING_SPECS_COLLECTION]
    cursor = collection.find({}).skip(skip).limit(limit).sort("created_at", -1)
    specs: List[ScreeningSpecification] = []
    async for raw in cursor:
        specs.append(await _to_screening_spec(raw))
    return specs


# ---------------------------------------------------------------------------
# Screening Result Repository
# ---------------------------------------------------------------------------


async def _to_screening_result(raw: Dict[str, Any]) -> ScreeningResult:
    return ScreeningResult(
        company_id=raw.get("company_id", ""),
        ticker=raw.get("ticker", ""),
        company_name=raw.get("company_name", ""),
        sector=raw.get("sector"),
        industry=raw.get("industry"),
        matched_rules=raw.get("matched_rules", []),
        rule_details=raw.get("rule_details", {}),
        metric_values=raw.get("metric_values", {}),
        match_score=raw.get("match_score", 1.0),
    )


async def save_screening_result(result_data: Dict[str, Any]) -> ScreeningResult:
    db = get_database()
    collection = db[SCREENING_RESULTS_COLLECTION]
    now = datetime.now(timezone.utc)
    result_data.setdefault("created_at", now)
    result_data.setdefault("updated_at", now)
    result = await collection.insert_one(result_data)
    created = await collection.find_one({"_id": result.inserted_id})
    if created is None:
        raise RuntimeError("Failed to retrieve created screening result")
    return await _to_screening_result(created)


async def list_screening_results(
    spec_id: Optional[str] = None,
    skip: int = 0,
    limit: int = 100,
) -> List[ScreeningResult]:
    db = get_database()
    collection = db[SCREENING_RESULTS_COLLECTION]
    filter_query: Dict[str, Any] = {}
    if spec_id:
        filter_query["spec_id"] = spec_id
    cursor = collection.find(filter_query).skip(skip).limit(limit)
    results: List[ScreeningResult] = []
    async for raw in cursor:
        results.append(await _to_screening_result(raw))
    return results


# ---------------------------------------------------------------------------
# Index creation
# ---------------------------------------------------------------------------


async def ensure_risk_indexes() -> None:
    """Create indexes for risk collections (idempotent)."""
    db = get_database()

    # risk_signals indexes
    await db[RISK_SIGNALS_COLLECTION].create_index(
        [("company_id", 1), ("signal_name", 1)],
        name="company_signal",
    )
    await db[RISK_SIGNALS_COLLECTION].create_index(
        [("ticker", 1)], name="risk_ticker_index"
    )
    await db[RISK_SIGNALS_COLLECTION].create_index(
        [("severity", 1)], name="risk_severity_index"
    )
    await db[RISK_SIGNALS_COLLECTION].create_index(
        [("status", 1)], name="risk_status_index"
    )
    await db[RISK_SIGNALS_COLLECTION].create_index(
        [("detection_date", -1)], name="risk_detection_date_desc"
    )

    # screening_rules indexes
    await db[SCREENING_RULES_COLLECTION].create_index(
        [("rule_type", 1)], name="rule_type_index"
    )

    # screening_specifications indexes
    await db[SCREENING_SPECS_COLLECTION].create_index(
        [("created_at", -1)], name="spec_created_at_desc"
    )

    # screening_results indexes
    await db[SCREENING_RESULTS_COLLECTION].create_index(
        [("spec_id", 1)], name="spec_id_index"
    )
    await db[SCREENING_RESULTS_COLLECTION].create_index(
        [("company_id", 1)], name="result_company_index"
    )
    await db[SCREENING_RESULTS_COLLECTION].create_index(
        [("ticker", 1)], name="result_ticker_index"
    )
