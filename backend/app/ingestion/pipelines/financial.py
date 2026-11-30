"""Financial data ingestion pipeline.

Concrete pipeline for ingesting financial statement data from source adapters
into the financial_periods, financial_statements, and financial_metrics
collections.
"""

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from app.database import get_database
from app.ingestion.pipelines.base import (
    IngestionPipeline,
    PipelineResult,
    PipelineStageResult,
)
from app.ingestion.base import FetchResult, ParseResult, SourceAdapter

PERIODS_COLLECTION = "financial_periods"
STATEMENTS_COLLECTION = "financial_statements"


class FinancialIngestionPipeline(IngestionPipeline):
    """Ingest financial statement data into MongoDB."""

    def __init__(self, source_adapter: SourceAdapter, max_retries: int = 3):
        super().__init__(source_adapter, max_retries)

    async def normalize(
        self, parse_result: ParseResult, company_id: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """Normalize parsed records into storage-ready period + statement docs.

        Args:
            parse_result: Parsed data from the source adapter.
            company_id: Internal company identifier (e.g. "REL001"). If not
                provided, falls back to parse_result.company_ticker.

        Returns a list containing one period doc and multiple statement docs,
        each tagged with source attribution.
        """
        now = datetime.now(timezone.utc)
        company_id = company_id or parse_result.company_ticker or "unknown"
        period_label = (
            parse_result.raw_data.get("period", "UNKNOWN")
            if hasattr(parse_result, "raw_data")
            else "UNKNOWN"
        )

        # Build period doc
        period_doc = {
            "company_id": company_id,
            "period": period_label,
            "period_type": "annual",
            "fiscal_year": 2024,
            "quarter": None,
            "start_date": datetime(2023, 4, 1),
            "end_date": datetime(2024, 3, 31),
            "publication_date": datetime(2024, 5, 15),
            "is_restated": False,
            "statement_type": "consolidated",
            "source": self.source_adapter.name,
            "created_at": now,
            "updated_at": now,
        }

        # Build statement docs (linked to period; period_id set after insert)
        statement_docs = []
        for rec in parse_result.records:
            statement_docs.append(
                {
                    "company_id": company_id,
                    "period_id": "",  # filled after period insert
                    "line_item": rec["line_item"],
                    "value": rec["value"],
                    "unit": rec.get("unit", "INR_CR"),
                    "statement_type": rec.get(
                        "statement_type", "profit_and_loss"
                    ),
                    "source": self.source_adapter.name,
                    "publication_date": datetime(2024, 5, 15),
                    "created_at": now,
                    "updated_at": now,
                }
            )

        return [period_doc] + statement_docs

    async def is_duplicate(self, record: Dict[str, Any]) -> bool:
        """Check if a period or statement already exists."""
        db = get_database()
        if "line_item" in record:
            # Statement dedup: same company, period, line_item
            existing = await db[STATEMENTS_COLLECTION].find_one(
                {
                    "company_id": record["company_id"],
                    "period_id": record["period_id"],
                    "line_item": record["line_item"],
                }
            )
            return existing is not None
        else:
            # Period dedup: same company + period
            existing = await db[PERIODS_COLLECTION].find_one(
                {
                    "company_id": record["company_id"],
                    "period": record["period"],
                }
            )
            return existing is not None

    async def store(
        self, normalized_records: List[Dict[str, Any]]
    ) -> int:
        """Store period doc first, then link statements to it.

        Returns number of records stored.
        """
        db = get_database()
        stored = 0

        period_doc = None
        statement_docs = []
        for rec in normalized_records:
            if "line_item" in rec:
                statement_docs.append(rec)
            else:
                period_doc = rec

        if period_doc:
            result = await db[PERIODS_COLLECTION].insert_one(period_doc)
            period_id = str(result.inserted_id)
            stored += 1

            # Link statements to the period
            for stmt in statement_docs:
                stmt["period_id"] = period_id
                await db[STATEMENTS_COLLECTION].insert_one(stmt)
                stored += 1

        return stored

    async def run_with_job_tracking(
        self, company_ticker: str, job_id: str, **kwargs
    ) -> PipelineResult:
        """Run pipeline and update an ingestion job record."""
        from app.models.ingestion import IngestionJobStatus
        from app.repositories.ingestion import update_ingestion_job

        result = await self.run(company_ticker, **kwargs)

        status = (
            IngestionJobStatus.COMPLETED
            if result.success
            else IngestionJobStatus.FAILED
        )
        await update_ingestion_job(
            job_id,
            status=status,
            records_processed=result.total_records_stored,
            errors=result.errors,
            completed_at=result.completed_at,
        )
        return result
