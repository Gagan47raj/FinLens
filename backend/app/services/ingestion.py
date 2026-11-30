"""Data ingestion service.

Orchestrates source adapters and pipelines, tracks ingestion jobs, and
provides the API layer with ingestion operations.
"""

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from app.database import get_database
from app.ingestion.base import SourceAdapter
from app.ingestion.pipelines.financial import FinancialIngestionPipeline
from app.ingestion.sources.sample import SampleSourceAdapter
from app.models.ingestion import IngestionJobCreate, IngestionJobStatus
from app.repositories import ingestion as ingestion_repo
from app.schemas.ingestion import IngestionRunRequest

# Registry of available source adapters. New adapters are registered here.
SOURCE_ADAPTERS: Dict[str, SourceAdapter] = {
    "sample": SampleSourceAdapter(),
}


def get_source_adapter(source: str) -> Optional[SourceAdapter]:
    """Get a source adapter by name. Returns None if not found."""
    return SOURCE_ADAPTERS.get(source)


def list_source_adapters() -> List[Dict[str, str]]:
    """List all registered source adapters."""
    return [
        {"name": adapter.name, "source": name}
        for name, adapter in SOURCE_ADAPTERS.items()
    ]


class IngestionService:
    """Service for running and tracking data ingestion jobs."""

    @staticmethod
    def _now() -> datetime:
        return datetime.now(timezone.utc)

    @staticmethod
    async def create_job(
        request: IngestionRunRequest,
    ) -> Dict[str, Any]:
        """Create a new ingestion job (pending)."""
        adapter = get_source_adapter(request.source)
        if adapter is None:
            raise ValueError(
                f"Source adapter '{request.source}' not found. "
                f"Available: {[a['source'] for a in list_source_adapters()]}"
            )

        job_data = IngestionJobCreate(
            source=request.source,
            company_ticker=request.company_ticker,
            status=IngestionJobStatus.PENDING,
        )
        job_dict = {
            **job_data.model_dump(),
            "created_at": IngestionService._now(),
            "updated_at": IngestionService._now(),
        }
        created = await ingestion_repo.create_ingestion_job(job_dict)
        return {
            "id": created.id,
            "source": created.source,
            "company_ticker": created.company_ticker,
            "status": created.status,
        }

    @staticmethod
    async def run_job(
        job_id: str,
    ) -> Dict[str, Any]:
        """Run an ingestion job end-to-end."""
        from bson import ObjectId

        db = get_database()
        job_raw = await db["ingestion_jobs"].find_one({"_id": ObjectId(job_id)})
        if job_raw is None:
            raise ValueError(f"Ingestion job '{job_id}' not found")

        # Mark running
        await ingestion_repo.update_ingestion_job(
            job_id,
            status=IngestionJobStatus.RUNNING,
            started_at=IngestionService._now(),
        )

        source = job_raw["source"]
        company_ticker = job_raw.get("company_ticker")

        adapter = get_source_adapter(source)
        if adapter is None:
            await ingestion_repo.update_ingestion_job(
                job_id,
                status=IngestionJobStatus.FAILED,
                errors=[f"Source adapter '{source}' not found"],
                completed_at=IngestionService._now(),
            )
            raise ValueError(f"Source adapter '{source}' not found")

        # Run pipeline for each ticker
        pipeline = FinancialIngestionPipeline(adapter)
        total_stored = 0
        all_errors: List[str] = []

        # Pre-load company master to map tickers -> internal company_id
        from app.repositories.company import list_companies as list_companies_repo

        companies = await list_companies_repo(limit=1000)
        ticker_to_company_id = {c.ticker: c.company_id for c in companies}

        if company_ticker:
            tickers = [company_ticker]
        else:
            tickers = list(ticker_to_company_id.keys())

        for ticker in tickers:
            try:
                company_id = ticker_to_company_id.get(ticker, ticker)
                result = await pipeline.run_with_job_tracking(
                    ticker,
                    job_id,
                    company_id=company_id,
                )
                total_stored += result.total_records_stored
                all_errors.extend(result.errors)
            except Exception as exc:
                logger_msg = f"Pipeline failed for {ticker}: {exc}"
                all_errors.append(logger_msg)

        # Final status
        final_status = (
            IngestionJobStatus.COMPLETED
            if not all_errors
            else IngestionJobStatus.COMPLETED
        )  # partial success still counts as completed
        await ingestion_repo.update_ingestion_job(
            job_id,
            status=final_status,
            records_processed=total_stored,
            errors=all_errors,
            completed_at=IngestionService._now(),
        )

        return {
            "id": job_id,
            "status": final_status,
            "records_processed": total_stored,
            "errors": all_errors,
        }

    @staticmethod
    async def list_jobs(
        source: Optional[str] = None,
        status: Optional[str] = None,
        skip: int = 0,
        limit: int = 50,
    ) -> Dict[str, Any]:
        """List ingestion jobs with pagination."""
        jobs = await ingestion_repo.list_ingestion_jobs(
            source=source, status=status, skip=skip, limit=limit
        )
        total = await ingestion_repo.count_ingestion_jobs(
            source=source, status=status
        )
        pages = (total + limit - 1) // limit if total else 0
        return {
            "items": [
                {
                    "id": j.id,
                    "source": j.source,
                    "company_ticker": j.company_ticker,
                    "status": j.status,
                    "records_processed": j.records_processed,
                    "errors": j.errors,
                    "started_at": j.started_at.isoformat()
                    if j.started_at
                    else None,
                    "completed_at": j.completed_at.isoformat()
                    if j.completed_at
                    else None,
                    "metadata": j.metadata,
                    "created_at": j.created_at.isoformat(),
                    "updated_at": j.updated_at.isoformat(),
                }
                for j in jobs
            ],
            "total": total,
            "page": skip // limit + 1 if limit else 1,
            "page_size": limit,
            "pages": pages,
        }

    @staticmethod
    async def get_job(job_id: str) -> Optional[Dict[str, Any]]:
        """Get a single ingestion job by ID."""
        job = await ingestion_repo.get_ingestion_job(job_id)
        if job is None:
            return None
        return {
            "id": job.id,
            "source": job.source,
            "company_ticker": job.company_ticker,
            "status": job.status,
            "records_processed": job.records_processed,
            "errors": job.errors,
            "started_at": job.started_at.isoformat() if job.started_at else None,
            "completed_at": job.completed_at.isoformat()
            if job.completed_at
            else None,
            "metadata": job.metadata,
            "created_at": job.created_at.isoformat(),
            "updated_at": job.updated_at.isoformat(),
        }
