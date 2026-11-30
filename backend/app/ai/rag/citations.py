"""Citation generation and validation for source-grounded responses.

Citations identify the document and relevant page/section whenever possible.
All citations are validated against the source documents to prevent
fabrication (Master Prompt §10).
"""

import hashlib
import logging
import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

logger = logging.getLogger("finlens.rag.citations")


@dataclass
class Citation:
    """A validated citation referencing a specific document location."""

    document_id: str
    document_title: str
    document_type: str
    company_id: str
    ticker: str
    page_number: Optional[int]
    section: Optional[str]
    content_snippet: str
    confidence: float  # 0-1, how well the citation supports the claim
    source: str
    publication_date: Optional[str] = None
    financial_year: Optional[int] = None
    quarter: Optional[int] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "document_id": self.document_id,
            "document_title": self.document_title,
            "document_type": self.document_type,
            "company_id": self.company_id,
            "ticker": self.ticker,
            "page_number": self.page_number,
            "section": self.section,
            "content_snippet": self.content_snippet,
            "confidence": self.confidence,
            "source": self.source,
            "publication_date": self.publication_date,
            "financial_year": self.financial_year,
            "quarter": self.quarter,
        }


class CitationGenerator:
    """Generates and validates citations for AI-generated responses.

    Every citation must reference an actual document chunk that exists in
    the database. Citations are never fabricated.
    """

    def __init__(self, db_client: Optional[Any] = None):
        self.db_client = db_client

    async def generate_citations(
        self,
        retrieval_results: List[Any],
        query: str,
        max_citations: int = 5,
    ) -> List[Citation]:
        """Generate citations from retrieval results.

        Each citation references a specific document chunk with page/section
        information. Citations are deduplicated by document_id.
        """
        citations: List[Citation] = []
        seen_documents: set = set()

        for r in retrieval_results:
            if len(citations) >= max_citations:
                break

            doc_id = r.document_id or ""
            if not doc_id or doc_id in seen_documents:
                continue

            seen_documents.add(doc_id)

            # Extract a relevant snippet from the content
            snippet = self._extract_snippet(r.content, query)

            citation = Citation(
                document_id=doc_id,
                document_title=r.metadata.get("document_title", "Untitled Document")
                if r.metadata
                else "Untitled Document",
                document_type=r.metadata.get("document_type", "unknown")
                if r.metadata
                else "unknown",
                company_id=r.company_id or "unknown",
                ticker=r.ticker or "unknown",
                page_number=r.page_number,
                section=r.section,
                content_snippet=snippet,
                confidence=r.score if hasattr(r, "score") else 0.5,
                source=r.source or "unknown",
                publication_date=r.metadata.get("publication_date")
                if r.metadata
                else None,
                financial_year=r.metadata.get("financial_year")
                if r.metadata
                else None,
                quarter=r.metadata.get("quarter") if r.metadata else None,
            )
            citations.append(citation)

        return citations

    def _extract_snippet(self, content: str, query: str, max_length: int = 200) -> str:
        """Extract a relevant snippet from content around query terms."""
        if not content:
            return ""

        content_lower = content.lower()
        query_terms = [t.strip().lower() for t in query.split() if t.strip()]

        # Find the best position (first occurrence of any query term)
        best_pos = -1
        for term in query_terms:
            pos = content_lower.find(term)
            if pos != -1 and (best_pos == -1 or pos < best_pos):
                best_pos = pos

        if best_pos == -1:
            # No query terms found; return beginning of content
            return content[:max_length] + ("..." if len(content) > max_length else "")

        # Extract snippet around the best position
        start = max(0, best_pos - max_length // 2)
        end = min(len(content), best_pos + max_length // 2)
        snippet = content[start:end]

        # Add ellipsis if truncated
        if start > 0:
            snippet = "..." + snippet
        if end < len(content):
            snippet = snippet + "..."

        return snippet

    async def validate_citation(
        self,
        citation: Citation,
        document_chunks: Optional[List[Dict[str, Any]]] = None,
    ) -> bool:
        """Validate that a citation references an actual document chunk.

        Returns True if the citation is valid (document and chunk exist),
        False otherwise. Never returns True for fabricated citations.
        """
        if not citation.document_id:
            return False

        # If we have document chunks available, verify the chunk exists
        if document_chunks is not None:
            for chunk in document_chunks:
                if chunk.get("document_id") == citation.document_id:
                    # Verify page/section if specified
                    if citation.page_number is not None:
                        if chunk.get("page_number") != citation.page_number:
                            continue
                    if citation.section is not None:
                        if chunk.get("section") != citation.section:
                            continue
                    return True
            return False

        # If using database client, verify document exists
        if self.db_client:
            try:
                doc = await self.db_client.get_document(citation.document_id)
                if doc:
                    return True
            except Exception as exc:
                logger.warning("Citation validation failed: %s", exc)

        # Cannot validate — return False (fail safe)
        return False

    def format_citation(self, citation: Citation, style: str = "inline") -> str:
        """Format a citation for display in an AI response.

        Args:
            citation: The citation to format.
            style: "inline" (e.g. [Reliance AR FY2024, p.42]) or
                   "footnote" (e.g. [1] Reliance Industries, Annual Report FY2024, p.42).
        """
        if style == "footnote":
            parts = [
                f"{citation.document_title}",
                f"({citation.document_type})",
            ]
            if citation.page_number:
                parts.append(f"p. {citation.page_number}")
            if citation.source:
                parts.append(f"Source: {citation.source}")
            return f"[{citation.document_id[:8]}] " + " ".join(parts)

        # Inline style
        parts = [citation.ticker or "Unknown"]
        if citation.document_type:
            parts.append(citation.document_type.replace("_", " ").title())
        if citation.page_number:
            parts.append(f"p. {citation.page_number}")
        return f"[{' | '.join(parts)}]"


def generate_citation_id(
    document_id: str, chunk_index: int, page_number: Optional[int] = None
) -> str:
    """Generate a deterministic citation ID."""
    base = f"{document_id}:{chunk_index}"
    if page_number is not None:
        base += f":{page_number}"
    return hashlib.sha256(base.encode()).hexdigest()[:16]
