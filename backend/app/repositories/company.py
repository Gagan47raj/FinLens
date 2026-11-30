"""Company repository.

Handles all database operations for the companies collection. Repositories are
responsible only for database access; business logic lives in services.
"""

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from app.database import get_database
from app.models.company import CompanyInDB, CompanyUpdate


COLLECTION_NAME = "companies"


async def ensure_company_indexes() -> None:
    """Create indexes for the companies collection (idempotent)."""
    db = get_database()
    await db[COLLECTION_NAME].create_index(
        [("company_id", 1)], unique=True, name="company_id_unique"
    )
    await db[COLLECTION_NAME].create_index(
        [("ticker", 1), ("exchange", 1)], unique=True, name="ticker_exchange_unique"
    )
    await db[COLLECTION_NAME].create_index(
        [("sector", 1)], name="sector_index"
    )
    await db[COLLECTION_NAME].create_index(
        [("is_active", 1)], name="is_active_index"
    )


async def _to_company_in_db(raw: Dict[str, Any]) -> CompanyInDB:
    """Convert a raw MongoDB document to a CompanyInDB model."""
    return CompanyInDB(
        id=str(raw["_id"]),
        company_id=raw["company_id"],
        name=raw["name"],
        ticker=raw["ticker"],
        exchange=raw.get("exchange", "NSE"),
        sector=raw.get("sector"),
        industry=raw.get("industry"),
        isin=raw.get("isin"),
        bse_code=raw.get("bse_code"),
        nse_symbol=raw.get("nse_symbol"),
        description=raw.get("description"),
        business_overview=raw.get("business_overview"),
        key_products_services=raw.get("key_products_services"),
        website=raw.get("website"),
        is_active=raw.get("is_active", True),
        created_at=raw["created_at"],
        updated_at=raw["updated_at"],
    )


async def create_company(company_data: Dict[str, Any]) -> CompanyInDB:
    """Insert a new company document."""
    db = get_database()
    collection = db[COLLECTION_NAME]
    result = await collection.insert_one(company_data)
    created = await collection.find_one({"_id": result.inserted_id})
    if created is None:
        raise RuntimeError("Failed to retrieve created company")
    return await _to_company_in_db(created)


async def get_company_by_id(company_id: str) -> Optional[CompanyInDB]:
    """Fetch a company by its internal company_id."""
    db = get_database()
    collection = db[COLLECTION_NAME]
    raw = await collection.find_one({"company_id": company_id})
    if raw is None:
        return None
    return await _to_company_in_db(raw)


async def get_company_by_ticker(ticker: str) -> Optional[CompanyInDB]:
    """Fetch a company by its primary ticker."""
    db = get_database()
    collection = db[COLLECTION_NAME]
    raw = await collection.find_one({"ticker": ticker.upper()})
    if raw is None:
        return None
    return await _to_company_in_db(raw)


async def list_companies(
    skip: int = 0,
    limit: int = 50,
    is_active: Optional[bool] = None,
) -> List[CompanyInDB]:
    """List companies with pagination and optional active filter."""
    db = get_database()
    collection = db[COLLECTION_NAME]
    filter_query: Dict[str, Any] = {}
    if is_active is not None:
        filter_query["is_active"] = is_active
    cursor = collection.find(filter_query).skip(skip).limit(limit)
    companies: List[CompanyInDB] = []
    async for raw in cursor:
        companies.append(await _to_company_in_db(raw))
    return companies


async def count_companies(is_active: Optional[bool] = None) -> int:
    """Count companies matching the filter."""
    db = get_database()
    collection = db[COLLECTION_NAME]
    filter_query: Dict[str, Any] = {}
    if is_active is not None:
        filter_query["is_active"] = is_active
    return await collection.count_documents(filter_query)


async def update_company(company_id: str, update_data: CompanyUpdate) -> Optional[CompanyInDB]:
    """Update a company's fields. Only non-None fields are updated."""
    db = get_database()
    collection = db[COLLECTION_NAME]
    update = {k: v for k, v in update_data.model_dump(exclude_unset=True).items() if v is not None}
    if not update:
        return await get_company_by_id(company_id)
    update["updated_at"] = datetime.now(timezone.utc)
    await collection.update_one({"company_id": company_id}, {"$set": update})
    return await get_company_by_id(company_id)


async def delete_company(company_id: str) -> bool:
    """Soft-delete a company by setting is_active to False."""
    db = get_database()
    collection = db[COLLECTION_NAME]
    result = await collection.update_one(
        {"company_id": company_id},
        {"$set": {"is_active": False, "updated_at": datetime.now(timezone.utc)}},
    )
    return result.modified_count > 0
