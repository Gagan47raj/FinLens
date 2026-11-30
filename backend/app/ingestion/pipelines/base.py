"""Ingestion pipeline base classes.

Pipeline stages (Master Prompt §3/C):
1. Fetching      - SourceAdapter.fetch()
2. Validation    - SourceAdapter.validate()
3. Parsing       - SourceAdapter.parse()
4. Normalization - normalize_record()
5. Deduplication - check existing records before insert
6. Storage       - Repository insert
7. Error logging - IngestionJob record with errors
8. Retry handling - retry failed fetches with backoff
9. Source attribution - every record carries source + source_record_id
"""

import asyncio
import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Callable, Dict, List, Optional

from app.ingestion.base import FetchResult, ParseResult, SourceAdapter

logger = logging.getLogger("finlens.ingestion")


@dataclass
class PipelineStageResult:
    """Result of a single pipeline stage."""

    stage: str
    success: bool
    records_processed: int = 0
    errors: List[str] = field(default_factory=list)


@dataclass
class PipelineResult:
    """Overall result of running the ingestion pipeline."""

    source: str
    company_ticker: str
    stages: List[PipelineStageResult] = field(default_factory=list)
    total_records_stored: int = 0
    success: bool = False
    errors: List[str] = field(default_factory=list)
    started_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    completed_at: Optional[datetime] = None

    def add_stage(self, stage: PipelineStageResult) -> None:
        self.stages.append(stage)
        if not stage.success:
            self.errors.extend(stage.errors)


class IngestionPipeline(ABC):
    """Abstract ingestion pipeline.

    Subclasses implement the concrete stage logic for a specific domain
    (financial statements, documents, announcements, etc.).
    """

    def __init__(self, source_adapter: SourceAdapter, max_retries: int = 3):
        self.source_adapter = source_adapter
        self.max_retries = max_retries

    @abstractmethod
    async def normalize(
        self, parse_result: ParseResult
    ) -> List[Dict[str, Any]]:
        """Normalize parsed records into a domain-specific storage format."""

    @abstractmethod
    async def store(
        self, normalized_records: List[Dict[str, Any]]
    ) -> int:
        """Store normalized records. Return count stored."""

    @abstractmethod
    async def is_duplicate(
        self, record: Dict[str, Any]
    ) -> bool:
        """Check if a record already exists (deduplication)."""

    async def fetch_with_retry(
        self, company_ticker: str, **kwargs
    ) -> FetchResult:
        """Fetch with exponential backoff retry."""
        last_error: Optional[Exception] = None
        for attempt in range(1, self.max_retries + 1):
            try:
                return await self.source_adapter.fetch(company_ticker, **kwargs)
            except Exception as exc:
                last_error = exc
                logger.warning(
                    "Fetch attempt %d/%d failed for %s from %s: %s",
                    attempt,
                    self.max_retries,
                    company_ticker,
                    self.source_adapter.name,
                    exc,
                )
                if attempt < self.max_retries:
                    await asyncio.sleep(2 ** attempt)  # backoff: 2s, 4s, ...
        raise last_error or RuntimeError("Fetch failed after retries")

    async def run(self, company_ticker: str, **kwargs) -> PipelineResult:
        """Run the full ingestion pipeline for a company.

        Stages: fetch -> validate -> parse -> normalize -> deduplicate -> store.
        """
        result = PipelineResult(
            source=self.source_adapter.name,
            company_ticker=company_ticker,
        )

        # Stage 1: Fetch
        try:
            fetch_result = await self.fetch_with_retry(company_ticker, **kwargs)
            result.add_stage(
                PipelineStageResult(
                    stage="fetch",
                    success=True,
                    records_processed=1,
                )
            )
        except Exception as exc:
            result.add_stage(
                PipelineStageResult(
                    stage="fetch",
                    success=False,
                    errors=[str(exc)],
                )
            )
            result.completed_at = datetime.now(timezone.utc)
            return result

        # Stage 2: Validate
        try:
            parse_result = await self.source_adapter.parse(fetch_result)
            is_valid = await self.source_adapter.validate(parse_result)
            if not is_valid:
                result.add_stage(
                    PipelineStageResult(
                        stage="validate",
                        success=False,
                        errors=["Validation failed"],
                    )
                )
                result.completed_at = datetime.now(timezone.utc)
                return result
            result.add_stage(
                PipelineStageResult(
                    stage="validate",
                    success=True,
                    records_processed=len(parse_result.records),
                )
            )
        except Exception as exc:
            result.add_stage(
                PipelineStageResult(
                    stage="validate",
                    success=False,
                    errors=[str(exc)],
                )
            )
            result.completed_at = datetime.now(timezone.utc)
            return result

        # Stage 3: Parse (already done above as part of validate flow)
        # Stage 4: Normalize
        try:
            normalized = await self.normalize(
                parse_result, company_id=kwargs.get("company_id")
            )
            result.add_stage(
                PipelineStageResult(
                    stage="normalize",
                    success=True,
                    records_processed=len(normalized),
                )
            )
        except Exception as exc:
            result.add_stage(
                PipelineStageResult(
                    stage="normalize",
                    success=False,
                    errors=[str(exc)],
                )
            )
            result.completed_at = datetime.now(timezone.utc)
            return result

        # Stage 5 & 6: Deduplicate + Store
        # Filter out duplicates first, then store all remaining records together
        # so that related records (period + statements) can be stored atomically.
        non_duplicates = []
        dup_skipped = 0
        for record in normalized:
            try:
                if await self.is_duplicate(record):
                    dup_skipped += 1
                else:
                    non_duplicates.append(record)
            except Exception as exc:
                logger.error("Deduplication check failed: %s", exc)
                result.errors.append(f"Dedup error: {exc}")

        stored = 0
        if non_duplicates:
            try:
                stored = await self.store(non_duplicates)
            except Exception as exc:
                logger.error("Failed to store records: %s", exc)
                result.errors.append(f"Store error: {exc}")

        result.add_stage(
            PipelineStageResult(
                stage="deduplicate_store",
                success=True,
                records_processed=stored,
                errors=(
                    [f"Skipped {dup_skipped} duplicates"]
                    if dup_skipped
                    else []
                ),
            )
        )
        result.total_records_stored = stored
        result.success = True
        result.completed_at = datetime.now(timezone.utc)
        return result
