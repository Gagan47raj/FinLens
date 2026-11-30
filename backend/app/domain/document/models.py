"""Document domain models.

Represents financial documents (annual reports, quarterly results,
investor presentations, earnings transcripts, announcements, disclosures)
and their chunks for RAG.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional


@dataclass
class DocumentType:
    """Document type constants."""

    ANNUAL_REPORT = "annual_report"
    QUARTERLY_RESULTS = "quarterly_results"
    INVESTOR_PRESENTATION = "investor_presentation"
    EARNINGS_TRANSCRIPT = "earnings_transcript"
    CORPORATE_ANNOUNCEMENT = "corporate_announcement"
    FINANCIAL_DISCLOSURE = "financial_disclosure"


@dataclass
class DocumentStatus:
    """Document processing status constants."""

    PENDING = "pending"
    PROCESSING = "processing"
    INDEXED = "indexed"
    FAILED = "failed"


@dataclass
class Document:
    """Document metadata model."""

    id: Optional[str] = None
    company_id: Optional[str] = None
    ticker: Optional[str] = None
    title: str = ""
    document_type: str = DocumentType.ANNUAL_REPORT
    financial_year: Optional[int] = None
    quarter: Optional[int] = None
    publication_date: Optional[datetime] = None
    source: str = ""
    source_document_id: Optional[str] = None
    file_path: Optional[str] = None
    file_size: Optional[int] = None
    mime_type: str = "application/pdf"
    page_count: Optional[int] = None
    status: str = DocumentStatus.PENDING
    metadata: Dict[str, Any] = field(default_factory=dict)
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "company_id": self.company_id,
            "ticker": self.ticker,
            "title": self.title,
            "document_type": self.document_type,
            "financial_year": self.financial_year,
            "quarter": self.quarter,
            "publication_date": self.publication_date.isoformat()
            if self.publication_date
            else None,
            "source": self.source,
            "source_document_id": self.source_document_id,
            "file_path": self.file_path,
            "file_size": self.file_size,
            "mime_type": self.mime_type,
            "page_count": self.page_count,
            "status": self.status,
            "metadata": self.metadata,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


@dataclass
class DocumentChunk:
    """Document chunk model for vector storage and retrieval."""

    id: Optional[str] = None
    document_id: Optional[str] = None
    company_id: Optional[str] = None
    ticker: Optional[str] = None
    chunk_index: int = 0
    content: str = ""
    page_number: Optional[int] = None
    section: Optional[str] = None
    embedding_id: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    created_at: Optional[datetime] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "document_id": self.document_id,
            "company_id": self.company_id,
            "ticker": self.ticker,
            "chunk_index": self.chunk_index,
            "content": self.content,
            "page_number": self.page_number,
            "section": self.section,
            "embedding_id": self.embedding_id,
            "metadata": self.metadata,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
