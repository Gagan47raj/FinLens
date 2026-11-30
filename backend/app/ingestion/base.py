"""Source adapter contract.

Every data source adapter must implement this interface. Adapters are
responsible for fetching raw data from a specific source (NSE, BSE, company IR
website, etc.) and returning it in a normalized, source-attributed form.

Source attribution is mandatory: every record returned by an adapter carries
the source name, source record identifier, and retrieval timestamp so that
every figure in FinLens AI is traceable to its origin.

Legal note (Master Prompt §3/C):
Never assume publicly accessible data is automatically permitted for commercial
reuse. Before enabling any real source adapter, review the source's terms of
service, rate limits, licensing, and access restrictions. Do not bypass
CAPTCHAs, authentication, anti-bot protections, or access restrictions.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional


@dataclass
class FetchResult:
    """Result of a fetch operation from a source adapter."""

    source: str
    source_record_id: str
    company_ticker: Optional[str] = None
    raw_data: Dict[str, Any] = field(default_factory=dict)
    fetched_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    etag: Optional[str] = None
    last_modified: Optional[datetime] = None
    errors: List[str] = field(default_factory=list)


@dataclass
class ParseResult:
    """Result of parsing raw source data into normalized financial records."""

    source: str
    source_record_id: str
    company_ticker: Optional[str] = None
    records: List[Dict[str, Any]] = field(default_factory=list)
    parse_errors: List[str] = field(default_factory=list)


class SourceAdapter(ABC):
    """Abstract base class for all data source adapters.

    Contract:
      - fetch(company_ticker, ...) -> FetchResult
      - parse(fetch_result) -> ParseResult
      - validate(parsed) -> bool
      - health_check() -> bool
    """

    @property
    @abstractmethod
    def name(self) -> str:
        """Human-readable source name (e.g. 'NSE', 'BSE', 'sample')."""

    @abstractmethod
    async def fetch(self, company_ticker: str, **kwargs) -> FetchResult:
        """Fetch raw data from the source for a given company ticker."""

    @abstractmethod
    async def parse(self, fetch_result: FetchResult) -> ParseResult:
        """Parse raw fetched data into normalized financial records."""

    @abstractmethod
    async def validate(self, parse_result: ParseResult) -> bool:
        """Validate parsed records. Return True if valid."""

    @abstractmethod
    async def health_check(self) -> bool:
        """Check if the source is reachable/healthy."""
