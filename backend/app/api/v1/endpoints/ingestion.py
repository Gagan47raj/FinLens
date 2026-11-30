"""Data ingestion API endpoints."""

from typing import Any, Dict, List, Optional

from fastapi import APIRouter, HTTPException, Query, status

from app.schemas.ingestion import (
    IngestionJobListResponse,
    IngestionJobResponse,
    IngestionRunRequest,
    IngestionRunResponse,
)
from app.services.ingestion import (
    IngestionService,
    get_source_adapter,
    list_source_adapters,
)

router = APIRouter()


# ---------------------------------------------------------------------------
# Source adapters
# ---------------------------------------------------------------------------


@router.get(
    "/ingestion/sources",
    response_model=List[Dict[str, str]],
    tags=["ingestion"],
)
async def list_sources() -> List[Dict[str, str]]:
    """List all registered data source adapters."""
    return list_source_adapters()


# ---------------------------------------------------------------------------
# Ingestion jobs
# ---------------------------------------------------------------------------


@router.post(
    "/ingestion/run",
    response_model=Dict[str, Any],
    status_code=status.HTTP_201_CREATED,
    tags=["ingestion"],
)
async def run_ingestion(request: IngestionRunRequest) -> Dict[str, Any]:
    """Create and immediately run an ingestion job.

    Creates a pending job, then executes the pipeline synchronously and
    updates the job with results. For large backfills this would be
    backgrounded (Phase 11+).
    """
    try:
        created = await IngestionService.create_job(request)
        job_id = created["id"]
        result = await IngestionService.run_job(job_id)
        return {
            "job_id": job_id,
            "status": result["status"],
            "records_processed": result["records_processed"],
            "errors": result["errors"],
            "message": f"Ingestion from '{request.source}' {'completed' if not result['errors'] else 'completed with errors'}",
        }
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


@router.get(
    "/ingestion/jobs",
    response_model=Dict[str, Any],
    tags=["ingestion"],
)
async def list_ingestion_jobs(
    source: Optional[str] = Query(None, description="Filter by source name"),
    status: Optional[str] = Query(
        None, description="Filter by job status"
    ),
    skip: int = Query(0, ge=0, description="Records to skip"),
    limit: int = Query(50, ge=1, le=200, description="Max records"),
) -> Dict[str, Any]:
    """List ingestion jobs with pagination and filtering."""
    return await IngestionService.list_jobs(
        source=source, status=status, skip=skip, limit=limit
    )


@router.get(
    "/ingestion/jobs/{job_id}",
    response_model=Dict[str, Any],
    tags=["ingestion"],
)
async def get_ingestion_job(job_id: str) -> Dict[str, Any]:
    """Get an ingestion job by ID."""
    job = await IngestionService.get_job(job_id)
    if job is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Ingestion job '{job_id}' not found",
        )
    return job
