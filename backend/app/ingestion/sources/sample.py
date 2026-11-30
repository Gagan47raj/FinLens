"""Sample source adapter.

This adapter provides clearly-marked sample data for development and testing.
It is NOT connected to any real market data source. Use it to validate the
ingestion pipeline before integrating real sources (which require legal review
of terms of service, rate limits, and licensing — see Master Prompt §3/C).
"""

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from app.ingestion.base import FetchResult, ParseResult, SourceAdapter


class SampleSourceAdapter(SourceAdapter):
    """Sample data adapter for pipeline development and testing.

    All records are marked with source="sample" so they are never mistaken for
    real ingested market data.
    """

    name = "sample"

    async def fetch(self, company_ticker: str, **kwargs) -> FetchResult:
        """Return sample raw data for the given ticker."""
        return FetchResult(
            source=self.name,
            source_record_id=f"sample-{company_ticker}-FY2024",
            company_ticker=company_ticker,
            raw_data={
                "ticker": company_ticker,
                "period": "FY2024",
                "revenue_from_operations": 100000,
                "net_profit": 15000,
                "total_debt": 50000,
                "shareholders_equity": 200000,
                "operating_cash_flow": 18000,
            },
            fetched_at=datetime.now(timezone.utc),
        )

    async def parse(self, fetch_result: FetchResult) -> ParseResult:
        """Parse sample raw data into normalized statement records."""
        raw = fetch_result.raw_data
        records: List[Dict[str, Any]] = [
            {
                "line_item": "revenue_from_operations",
                "value": float(raw.get("revenue_from_operations", 0)),
                "unit": "INR_CR",
                "statement_type": "profit_and_loss",
            },
            {
                "line_item": "net_profit",
                "value": float(raw.get("net_profit", 0)),
                "unit": "INR_CR",
                "statement_type": "profit_and_loss",
            },
            {
                "line_item": "total_debt",
                "value": float(raw.get("total_debt", 0)),
                "unit": "INR_CR",
                "statement_type": "balance_sheet",
            },
            {
                "line_item": "shareholders_equity",
                "value": float(raw.get("shareholders_equity", 0)),
                "unit": "INR_CR",
                "statement_type": "balance_sheet",
            },
            {
                "line_item": "operating_cash_flow",
                "value": float(raw.get("operating_cash_flow", 0)),
                "unit": "INR_CR",
                "statement_type": "cash_flow",
            },
        ]
        return ParseResult(
            source=self.name,
            source_record_id=fetch_result.source_record_id,
            company_ticker=fetch_result.company_ticker,
            records=records,
        )

    async def validate(self, parse_result: ParseResult) -> bool:
        """Sample validation: ensure at least one record exists."""
        return len(parse_result.records) > 0

    async def health_check(self) -> bool:
        """Sample source is always healthy."""
        return True
