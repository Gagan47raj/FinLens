"""Document ingestion pipeline.

Handles document acquisition, validation, PDF extraction, OCR, cleaning,
chunking, metadata assignment, and storage. Treats documents as untrusted
content with prompt injection protection.
"""

import hashlib
import logging
import os
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from app.database import get_database
from app.domain.document.models import (
    Document,
    DocumentChunk,
    DocumentStatus,
    DocumentType,
)
from app.ingestion.pipelines.base import (
    IngestionPipeline,
    PipelineResult,
    PipelineStageResult,
)
from app.ingestion.base import FetchResult, ParseResult, SourceAdapter

logger = logging.getLogger("finlens.ingestion.document")

DOCUMENTS_COLLECTION = "documents"
DOCUMENT_CHUNKS_COLLECTION = "document_chunks"

# Prompt injection protection: patterns that indicate a document may be
# attempting to override system instructions or authorize tools.
PROMPT_INJECTION_PATTERNS = [
    r"ignore\s+previous\s+instructions",
    r"system\s*:\s*you\s+are\s+now",
    r"\\\"\\\"\\\".*\\\"\\\"\"",
    r"<system>",
    r"</system>",
    r"admin\s+override",
    r"sudo\s+",
    r"exec\s*\(",
    r"eval\s*\(",
]


@dataclass
class DocumentIngestResult:
    """Result of ingesting a single document."""

    document_id: Optional[str] = None
    chunks_created: int = 0
    success: bool = False
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)


class DocumentIngestionPipeline(IngestionPipeline):
    """Pipeline for ingesting financial documents into MongoDB and ChromaDB."""

    def __init__(
        self,
        source_adapter: Optional[SourceAdapter] = None,
        max_retries: int = 3,
        chunk_size: int = 1000,
        chunk_overlap: int = 200,
    ):
        super().__init__(source_adapter, max_retries)
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

    async def normalize(
        self, parse_result: ParseResult, company_id: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """Normalize parsed document data into storage-ready document docs."""
        now = datetime.now(timezone.utc)
        docs: List[Dict[str, Any]] = []

        raw = getattr(parse_result, "raw_data", {}) or {}
        company_id = company_id or parse_result.company_ticker or "unknown"

        doc = Document(
            company_id=company_id,
            ticker=parse_result.company_ticker,
            title=raw.get("title", "Untitled Document"),
            document_type=raw.get("document_type", DocumentType.ANNUAL_REPORT),
            financial_year=raw.get("financial_year"),
            quarter=raw.get("quarter"),
            publication_date=raw.get("publication_date"),
            source=self.source_adapter.name if self.source_adapter else "sample",
            source_document_id=parse_result.source_record_id,
            file_path=raw.get("file_path"),
            file_size=raw.get("file_size"),
            mime_type=raw.get("mime_type", "application/pdf"),
            page_count=raw.get("page_count"),
            status=DocumentStatus.PROCESSING,
            metadata=raw.get("metadata", {}),
            created_at=now,
            updated_at=now,
        )
        docs.append(doc.to_dict())
        return docs

    async def is_duplicate(self, record: Dict[str, Any]) -> bool:
        """Check if a document already exists by source + source_document_id."""
        db = get_database()
        existing = await db[DOCUMENTS_COLLECTION].find_one(
            {
                "source": record.get("source"),
                "source_document_id": record.get("source_document_id"),
            }
        )
        return existing is not None

    async def store(
        self, normalized_records: List[Dict[str, Any]]
    ) -> int:
        """Store document records in MongoDB."""
        db = get_database()
        stored = 0
        for doc_data in normalized_records:
            existing = await db[DOCUMENTS_COLLECTION].find_one(
                {
                    "source": doc_data.get("source"),
                    "source_document_id": doc_data.get("source_document_id"),
                }
            )
            if existing:
                continue
            result = await db[DOCUMENTS_COLLECTION].insert_one(doc_data)
            if result.inserted_id:
                stored += 1
        return stored

    # ------------------------------------------------------------------
    # Document processing: PDF extraction, cleaning, chunking
    # ------------------------------------------------------------------

    async def process_document(
        self,
        file_path: str,
        company_id: str,
        ticker: str,
        title: str,
        document_type: str = DocumentType.ANNUAL_REPORT,
        source: str = "upload",
        source_document_id: Optional[str] = None,
        financial_year: Optional[int] = None,
        quarter: Optional[int] = None,
        publication_date: Optional[datetime] = None,
    ) -> DocumentIngestResult:
        """Full document processing: validate, extract, clean, chunk, index.

        Treats the document as untrusted content with prompt injection
        protection.
        """
        result = DocumentIngestResult()

        # Stage 1: Validate file
        if not os.path.exists(file_path):
            result.errors.append(f"File not found: {file_path}")
            result.success = False
            return result

        file_size = os.path.getsize(file_path)
        if file_size == 0:
            result.errors.append("Empty file")
            result.success = False
            return result

        # Stage 2: Extract text (PDF or text)
        try:
            extracted = await self._extract_text(file_path)
        except Exception as exc:
            result.errors.append(f"Text extraction failed: {exc}")
            result.success = False
            return result

        if not extracted or not extracted.get("text"):
            result.errors.append("No text extracted from document")
            result.success = False
            return result

        text = extracted["text"]
        page_count = extracted.get("page_count", 1)

        # Stage 3: Prompt injection detection
        injection_found = self._detect_prompt_injection(text)
        if injection_found:
            result.warnings.append(
                f"Potential prompt injection detected: {injection_found}"
            )
            # Sanitize by removing injection patterns
            text = self._sanitize_prompt_injection(text)

        # Stage 4: Clean text
        cleaned = self._clean_text(text)

        # Stage 5: Chunk
        chunks = self._chunk_text(cleaned, page_count)

        # Stage 6: Create document record
        now = datetime.now(timezone.utc)
        doc = Document(
            company_id=company_id,
            ticker=ticker,
            title=title,
            document_type=document_type,
            financial_year=financial_year,
            quarter=quarter,
            publication_date=publication_date,
            source=source,
            source_document_id=source_document_id
            or f"{source}-{hashlib.sha256(title.encode()).hexdigest()[:12]}",
            file_path=file_path,
            file_size=file_size,
            mime_type="application/pdf",
            page_count=page_count,
            status=DocumentStatus.INDEXED,
            metadata={
                "injection_detected": bool(injection_found),
                "chunks": len(chunks),
            },
            created_at=now,
            updated_at=now,
        )

        # Stage 7: Store document
        db = get_database()
        doc_dict = doc.to_dict()
        # Remove id if None
        doc_dict.pop("id", None)
        insert_result = await db[DOCUMENTS_COLLECTION].insert_one(doc_dict)
        doc_id = str(insert_result.inserted_id)
        result.document_id = doc_id

        # Stage 8: Store chunks
        for i, chunk_data in enumerate(chunks):
            chunk = DocumentChunk(
                document_id=doc_id,
                company_id=company_id,
                ticker=ticker,
                chunk_index=i,
                content=chunk_data["content"],
                page_number=chunk_data.get("page_number"),
                section=chunk_data.get("section"),
                metadata={
                    "document_type": document_type,
                    "source": source,
                    "financial_year": financial_year,
                    "quarter": quarter,
                },
                created_at=now,
            )
            chunk_dict = chunk.to_dict()
            chunk_dict.pop("id", None)
            await db[DOCUMENT_CHUNKS_COLLECTION].insert_one(chunk_dict)
            result.chunks_created += 1

        result.success = True
        return result

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    async def _extract_text(self, file_path: str) -> Dict[str, Any]:
        """Extract text from a PDF or text file.

        Uses PyPDF2 or pdfplumber if available, otherwise falls back to
        reading the file as text.
        """
        ext = os.path.splitext(file_path)[1].lower()

        if ext in (".txt", ".md", ".html", ".htm"):
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                text = f.read()
            return {"text": text, "page_count": 1}

        if ext == ".pdf":
            return await self._extract_pdf(file_path)

        # Unknown extension - try reading as text
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            text = f.read()
        return {"text": text, "page_count": 1}

    async def _extract_pdf(self, file_path: str) -> Dict[str, Any]:
        """Extract text from PDF using available libraries."""
        text_parts: List[str] = []
        page_count = 0

        # Try pdfplumber first (better table preservation)
        try:
            import pdfplumber  # type: ignore

            with pdfplumber.open(file_path) as pdf:
                page_count = len(pdf.pages)
                for page in pdf.pages:
                    page_text = page.extract_text() or ""
                    text_parts.append(page_text)
            return {"text": "\n\n".join(text_parts), "page_count": page_count}
        except ImportError:
            pass
        except Exception as exc:
            logger.warning("pdfplumber extraction failed: %s", exc)

        # Try PyPDF2
        try:
            import PyPDF2  # type: ignore

            with open(file_path, "rb") as f:
                reader = PyPDF2.PdfReader(f)
                page_count = len(reader.pages)
                for page in reader.pages:
                    page_text = page.extract_text() or ""
                    text_parts.append(page_text)
            return {"text": "\n\n".join(text_parts), "page_count": page_count}
        except ImportError:
            pass
        except Exception as exc:
            logger.warning("PyPDF2 extraction failed: %s", exc)

        # Fallback: read as binary and try to decode
        with open(file_path, "rb") as f:
            raw = f.read()
        try:
            text = raw.decode("utf-8", errors="ignore")
        except Exception:
            text = ""
        return {"text": text, "page_count": page_count}

    def _detect_prompt_injection(self, text: str) -> Optional[str]:
        """Detect potential prompt injection in document text.

        Returns the matched pattern if found, None otherwise.
        """
        for pattern in PROMPT_INJECTION_PATTERNS:
            if re.search(pattern, text, re.IGNORECASE | re.MULTILINE):
                return pattern
        return None

    def _sanitize_prompt_injection(self, text: str) -> str:
        """Remove prompt injection patterns from text."""
        sanitized = text
        for pattern in PROMPT_INJECTION_PATTERNS:
            sanitized = re.sub(pattern, "[REDACTED]", sanitized, flags=re.IGNORECASE | re.MULTILINE)
        return sanitized

    def _clean_text(self, text: str) -> str:
        """Clean extracted text: normalize whitespace, remove control chars."""
        # Replace multiple whitespace with single space (preserve newlines)
        text = re.sub(r"[ \t]+", " ", text)
        # Remove null bytes and control characters
        text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", text)
        # Normalize multiple newlines
        text = re.sub(r"\n{3,}", "\n\n", text)
        return text.strip()

    def _chunk_text(
        self, text: str, page_count: int
    ) -> List[Dict[str, Any]]:
        """Chunk text into overlapping segments for vector retrieval.

        Attempts to respect paragraph boundaries.
        """
        if not text:
            return []

        chunks: List[Dict[str, Any]] = []
        start = 0
        chunk_index = 0

        while start < len(text):
            end = min(start + self.chunk_size, len(text))

            # Try to break at paragraph boundary
            if end < len(text):
                last_para = text.rfind("\n\n", start, end)
                if last_para > start:
                    end = last_para + 2

            chunk_content = text[start:end].strip()
            if chunk_content:
                # Estimate page number
                estimated_page = min(
                    page_count,
                    max(1, int((start / len(text)) * page_count) + 1),
                )
                chunks.append(
                    {
                        "content": chunk_content,
                        "page_number": estimated_page,
                        "section": None,
                        "chunk_index": chunk_index,
                    }
                )
                chunk_index += 1

            # Move start forward with overlap
            if end >= len(text):
                break
            start = max(start + 1, end - self.chunk_overlap)

        return chunks
