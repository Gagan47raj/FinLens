"""Ingestion job repository.

Tracks ingestion pipeline runs in the `ingestion_jobs` collection for
auditability and observability.
"""

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from app.database import get_database
from app.models.ingestion import IngestionJobInDB, IngestionJobUpdate

COLLECTION_NAME = "ingestion_jobs"


async def _to_job_in_db(raw: Dict[str, Any]) -> IngestionJobInDB:
    return IngestionJobInDB(
        id=str(raw["_id"]),
        source=raw["source"],
        company_ticker=raw.get("company_ticker"),
        status=raw.get("status", "pending"),
        records_processed=raw.get("records_processed", 0),
        errors=raw.get("errors", []),
        started_at=raw.get("started_at"),
        completed_at=raw.get("completed_at"),
        metadata=raw.get("metadata", {}),
        created_at=raw["created_at"],
        updated_at=raw["updated_at"],
    )


async def create_ingestion_job(job_data: Dict[str, Any]) -> IngestionJobInDB:
    """Create a new ingestion job record."""
    db = get_database()
    collection = db[COLLECTION_NAME]
    now = datetime.now(timezone.utc)
    job_data.setdefault("created_at", now)
    job_data.setdefault("updated_at", now)
    result = await collection.insert_one(job_data)
    created = await collection.find_one({"_id": result.inserted_id})
    if created is None:
        raise RuntimeError("Failed to retrieve created ingestion job")
    return await _to_job_in_db(created)


async def get_ingestion_job(job_id: str) -> Optional[IngestionJobInDB]:
    """Get an ingestion job by ID."""
    from bson import ObjectId

    db = get_database()
    collection = db[COLLECTION_NAME]
    raw = await collection.find_one({"_id": ObjectId(job_id)})
    if raw is None:
        return None
    return await _to_job_in_db(raw)


async def list_ingestion_jobs(
    source: Optional[str] = None,
    status: Optional[str] = None,
    skip: int = 0,
    limit: int = 50,
) -> List[IngestionJobInDB]:
    """List ingestion jobs with pagination and optional filtering."""
    db = get_database()
    collection = db[COLLECTION_NAME]
    filter_query: Dict[str, Any] = {}
    if source:
        filter_query["source"] = source
    if status:
        filter_query["status"] = status
    cursor = (
        collection.find(filter_query)
        .skip(skip)
        .limit(limit)
        .sort("created_at", -1)
    )
    jobs: List[IngestionJobInDB] = []
    async for raw in cursor:
        jobs.append(await _to_job_in_db(raw))
    return jobs


async def count_ingestion_jobs(
    source: Optional[str] = None,
    status: Optional[str] = None,
) -> int:
    """Count ingestion jobs matching the filter."""
    db = get_database()
    collection = db[COLLECTION_NAME]
    filter_query: Dict[str, Any] = {}
    if source:
        filter_query["source"] = source
    if status:
        filter_query["status"] = status
    return await collection.count_documents(filter_query)


async def update_ingestion_job(
    job_id: str,
    status: Optional[str] = None,
    records_processed: Optional[int] = None,
    errors: Optional[List[str]] = None,
    started_at: Optional[datetime] = None,
    completed_at: Optional[datetime] = None,
) -> Optional[IngestionJobInDB]:
    """Update an ingestion job's status and results."""
    from bson import ObjectId

    db = get_database()
    collection = db[COLLECTION_NAME]
    update: Dict[str, Any] = {}
    if status is not None:
        update["status"] = status
    if records_processed is not None:
        update["records_processed"] = records_processed
    if errors is not None:
        update["errors"] = errors
    if started_at is not None:
        update["started_at"] = started_at
    if completed_at is not None:
        update["completed_at"] = completed_at
    if not update:
        return await get_ingestion_job(job_id)
    update["updated_at"] = datetime.now(timezone.utc)
    await collection.update_one({"_id": ObjectId(job_id)}, {"$set": update})
    return await get_ingestion_job(job_id)


async def ensure_ingestion_indexes() -> None:
    """Create indexes for the ingestion_jobs collection."""
    db = get_database()
    await db[COLLECTION_NAME].create_index(
        [("source", 1), ("status", 1)], name="source_status"
    )
    await db[COLLECTION_NAME].create_index(
        [("company_ticker", 1)], name="company_ticker_index"
    )
    await db[COLLECTION_NAME].create_index(
        [("created_at", -1)], name="created_at_desc"
    )
