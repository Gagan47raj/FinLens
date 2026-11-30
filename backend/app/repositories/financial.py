"""Financial data repositories.

Handles all database operations for financial_periods, financial_statements,
and financial_metrics collections. Repositories are responsible only for
database access; business logic lives in services.
"""

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from app.database import get_database
from app.models.financial import (
    FinancialMetricInDB,
    FinancialPeriodInDB,
    FinancialStatementInDB,
    FinancialMetricUpdate,
    FinancialPeriodUpdate,
    FinancialStatementUpdate,
)


# ---------------------------------------------------------------------------
# Financial Period Repository
# ---------------------------------------------------------------------------


PERIOD_COLLECTION = "financial_periods"


async def _to_period_in_db(raw: Dict[str, Any]) -> FinancialPeriodInDB:
    return FinancialPeriodInDB(
        id=str(raw["_id"]),
        company_id=raw["company_id"],
        period=raw["period"],
        period_type=raw["period_type"],
        fiscal_year=raw["fiscal_year"],
        quarter=raw.get("quarter"),
        start_date=raw["start_date"],
        end_date=raw["end_date"],
        publication_date=raw.get("publication_date"),
        is_restated=raw.get("is_restated", False),
        statement_type=raw.get("statement_type", "consolidated"),
        source=raw.get("source", "seed"),
        created_at=raw["created_at"],
        updated_at=raw["updated_at"],
    )


async def create_financial_period(period_data: Dict[str, Any]) -> FinancialPeriodInDB:
    db = get_database()
    collection = db[PERIOD_COLLECTION]
    now = datetime.now(timezone.utc)
    period_data.setdefault("created_at", now)
    period_data.setdefault("updated_at", now)
    result = await collection.insert_one(period_data)
    created = await collection.find_one({"_id": result.inserted_id})
    if created is None:
        raise RuntimeError("Failed to retrieve created financial period")
    return await _to_period_in_db(created)


async def get_financial_period_by_id(period_id: str) -> Optional[FinancialPeriodInDB]:
    from bson import ObjectId

    db = get_database()
    collection = db[PERIOD_COLLECTION]
    raw = await collection.find_one({"_id": ObjectId(period_id)})
    if raw is None:
        return None
    return await _to_period_in_db(raw)


async def list_financial_periods(
    company_id: Optional[str] = None,
    period_type: Optional[str] = None,
    fiscal_year: Optional[int] = None,
    skip: int = 0,
    limit: int = 50,
) -> List[FinancialPeriodInDB]:
    db = get_database()
    collection = db[PERIOD_COLLECTION]
    filter_query: Dict[str, Any] = {}
    if company_id:
        filter_query["company_id"] = company_id
    if period_type:
        filter_query["period_type"] = period_type
    if fiscal_year is not None:
        filter_query["fiscal_year"] = fiscal_year
    cursor = collection.find(filter_query).skip(skip).limit(limit).sort("end_date", -1)
    periods: List[FinancialPeriodInDB] = []
    async for raw in cursor:
        periods.append(await _to_period_in_db(raw))
    return periods


async def count_financial_periods(
    company_id: Optional[str] = None,
    period_type: Optional[str] = None,
    fiscal_year: Optional[int] = None,
) -> int:
    db = get_database()
    collection = db[PERIOD_COLLECTION]
    filter_query: Dict[str, Any] = {}
    if company_id:
        filter_query["company_id"] = company_id
    if period_type:
        filter_query["period_type"] = period_type
    if fiscal_year is not None:
        filter_query["fiscal_year"] = fiscal_year
    return await collection.count_documents(filter_query)


async def update_financial_period(
    period_id: str, update_data: FinancialPeriodUpdate
) -> Optional[FinancialPeriodInDB]:
    from bson import ObjectId

    db = get_database()
    collection = db[PERIOD_COLLECTION]
    update = {k: v for k, v in update_data.model_dump(exclude_unset=True).items() if v is not None}
    if not update:
        return await get_financial_period_by_id(period_id)
    update["updated_at"] = datetime.now(timezone.utc)
    await collection.update_one({"_id": ObjectId(period_id)}, {"$set": update})
    return await get_financial_period_by_id(period_id)


async def delete_financial_period(period_id: str) -> bool:
    from bson import ObjectId

    db = get_database()
    collection = db[PERIOD_COLLECTION]
    result = await collection.delete_one({"_id": ObjectId(period_id)})
    return result.deleted_count > 0


# ---------------------------------------------------------------------------
# Financial Statement Repository
# ---------------------------------------------------------------------------


STATEMENT_COLLECTION = "financial_statements"


async def _to_statement_in_db(raw: Dict[str, Any]) -> FinancialStatementInDB:
    return FinancialStatementInDB(
        id=str(raw["_id"]),
        company_id=raw["company_id"],
        period_id=str(raw["period_id"]),
        line_item=raw["line_item"],
        value=raw["value"],
        unit=raw.get("unit", "INR_CR"),
        statement_type=raw.get("statement_type", "profit_and_loss"),
        source=raw.get("source", "seed"),
        publication_date=raw.get("publication_date"),
        created_at=raw["created_at"],
        updated_at=raw["updated_at"],
    )


async def create_financial_statement(
    statement_data: Dict[str, Any],
) -> FinancialStatementInDB:
    db = get_database()
    collection = db[STATEMENT_COLLECTION]
    now = datetime.now(timezone.utc)
    statement_data.setdefault("created_at", now)
    statement_data.setdefault("updated_at", now)
    result = await collection.insert_one(statement_data)
    created = await collection.find_one({"_id": result.inserted_id})
    if created is None:
        raise RuntimeError("Failed to retrieve created financial statement")
    return await _to_statement_in_db(created)


async def list_financial_statements(
    company_id: Optional[str] = None,
    period_id: Optional[str] = None,
    statement_type: Optional[str] = None,
    skip: int = 0,
    limit: int = 100,
) -> List[FinancialStatementInDB]:
    db = get_database()
    collection = db[STATEMENT_COLLECTION]
    filter_query: Dict[str, Any] = {}
    if company_id:
        filter_query["company_id"] = company_id
    if period_id:
        filter_query["period_id"] = period_id
    if statement_type:
        filter_query["statement_type"] = statement_type
    cursor = collection.find(filter_query).skip(skip).limit(limit).sort("line_item", 1)
    statements: List[FinancialStatementInDB] = []
    async for raw in cursor:
        statements.append(await _to_statement_in_db(raw))
    return statements


async def count_financial_statements(
    company_id: Optional[str] = None,
    period_id: Optional[str] = None,
    statement_type: Optional[str] = None,
) -> int:
    db = get_database()
    collection = db[STATEMENT_COLLECTION]
    filter_query: Dict[str, Any] = {}
    if company_id:
        filter_query["company_id"] = company_id
    if period_id:
        filter_query["period_id"] = period_id
    if statement_type:
        filter_query["statement_type"] = statement_type
    return await collection.count_documents(filter_query)


async def get_financial_statement_value(
    company_id: str, period_id: str, line_item: str
) -> Optional[float]:
    """Retrieve a single statement line-item value by company, period, and line item."""
    db = get_database()
    collection = db[STATEMENT_COLLECTION]
    raw = await collection.find_one(
        {
            "company_id": company_id,
            "period_id": period_id,
            "line_item": line_item,
        }
    )
    if raw is None:
        return None
    return raw.get("value")


# ---------------------------------------------------------------------------
# Financial Metric Repository
# ---------------------------------------------------------------------------


METRIC_COLLECTION = "financial_metrics"


async def _to_metric_in_db(raw: Dict[str, Any]) -> FinancialMetricInDB:
    return FinancialMetricInDB(
        id=str(raw["_id"]),
        company_id=raw["company_id"],
        period_id=str(raw["period_id"]),
        metric_name=raw["metric_name"],
        value=raw.get("value"),
        unit=raw.get("unit", "PERCENT"),
        formula=raw.get("formula", ""),
        input_values=raw.get("input_values", {}),
        reporting_periods=raw.get("reporting_periods", []),
        validation_status=raw.get("validation_status", "verified"),
        source=raw.get("source", "financial_engine"),
        created_at=raw["created_at"],
        updated_at=raw["updated_at"],
    )


async def create_financial_metric(metric_data: Dict[str, Any]) -> FinancialMetricInDB:
    db = get_database()
    collection = db[METRIC_COLLECTION]
    now = datetime.now(timezone.utc)
    metric_data.setdefault("created_at", now)
    metric_data.setdefault("updated_at", now)
    result = await collection.insert_one(metric_data)
    created = await collection.find_one({"_id": result.inserted_id})
    if created is None:
        raise RuntimeError("Failed to retrieve created financial metric")
    return await _to_metric_in_db(created)


async def list_financial_metrics(
    company_id: Optional[str] = None,
    period_id: Optional[str] = None,
    metric_name: Optional[str] = None,
    skip: int = 0,
    limit: int = 100,
) -> List[FinancialMetricInDB]:
    db = get_database()
    collection = db[METRIC_COLLECTION]
    filter_query: Dict[str, Any] = {}
    if company_id:
        filter_query["company_id"] = company_id
    if period_id:
        filter_query["period_id"] = period_id
    if metric_name:
        filter_query["metric_name"] = metric_name
    cursor = collection.find(filter_query).skip(skip).limit(limit).sort("metric_name", 1)
    metrics: List[FinancialMetricInDB] = []
    async for raw in cursor:
        metrics.append(await _to_metric_in_db(raw))
    return metrics


async def count_financial_metrics(
    company_id: Optional[str] = None,
    period_id: Optional[str] = None,
    metric_name: Optional[str] = None,
) -> int:
    db = get_database()
    collection = db[METRIC_COLLECTION]
    filter_query: Dict[str, Any] = {}
    if company_id:
        filter_query["company_id"] = company_id
    if period_id:
        filter_query["period_id"] = period_id
    if metric_name:
        filter_query["metric_name"] = metric_name
    return await collection.count_documents(filter_query)


async def get_financial_metric(
    company_id: str, period_id: str, metric_name: str
) -> Optional[FinancialMetricInDB]:
    """Retrieve a single metric by company, period, and metric name."""
    db = get_database()
    collection = db[METRIC_COLLECTION]
    raw = await collection.find_one(
        {
            "company_id": company_id,
            "period_id": period_id,
            "metric_name": metric_name,
        }
    )
    if raw is None:
        return None
    return await _to_metric_in_db(raw)


# ---------------------------------------------------------------------------
# Index creation
# ---------------------------------------------------------------------------


async def ensure_financial_indexes() -> None:
    """Create indexes for financial collections (idempotent)."""
    db = get_database()

    # financial_periods indexes
    await db[PERIOD_COLLECTION].create_index(
        [("company_id", 1), ("period_type", 1), ("fiscal_year", 1)],
        name="company_period_type_fy",
    )
    await db[PERIOD_COLLECTION].create_index(
        [("company_id", 1), ("end_date", -1)],
        name="company_end_date",
    )
    await db[PERIOD_COLLECTION].create_index(
        [("company_id", 1), ("period", 1)], unique=True, name="company_period_unique"
    )

    # financial_statements indexes
    await db[STATEMENT_COLLECTION].create_index(
        [("company_id", 1), ("period_id", 1), ("line_item", 1)],
        name="company_period_lineitem",
    )
    await db[STATEMENT_COLLECTION].create_index(
        [("company_id", 1), ("statement_type", 1)],
        name="company_statement_type",
    )

    # financial_metrics indexes
    await db[METRIC_COLLECTION].create_index(
        [("company_id", 1), ("period_id", 1), ("metric_name", 1)],
        name="company_period_metric",
    )
    await db[METRIC_COLLECTION].create_index(
        [("company_id", 1), ("metric_name", 1)],
        name="company_metric",
    )
