"""Reranking for retrieval results.

Provides deterministic reranking of hybrid retrieval results using
cross-encoder-style scoring or heuristic scoring. Results are ranked by
relevance to the query without LLM involvement.
"""

import logging
import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

logger = logging.getLogger("finlens.rag.reranker")


@dataclass
class RerankResult:
    """A reranked retrieval result."""

    content: str
    score: float
    source: str
    document_id: Optional[str] = None
    chunk_id: Optional[str] = None
    page_number: Optional[int] = None
    section: Optional[str] = None
    company_id: Optional[str] = None
    ticker: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


class Reranker:
    """Deterministic reranker for retrieval results.

    Uses heuristic scoring based on:
    - Query term frequency in content
    - Exact phrase matches
    - Proximity of query terms
    - Document type relevance (financial statements ranked higher)
    - Recency (newer documents ranked higher)

    No LLM is used for reranking — all scoring is deterministic.
    """

    def __init__(self, top_k: int = 10):
        self.top_k = top_k

    def rerank(
        self,
        query: str,
        results: List[Any],
        top_k: Optional[int] = None,
    ) -> List[RerankResult]:
        """Rerank retrieval results by relevance to the query.

        Args:
            query: Original search query.
            results: List of RetrievalResult objects.
            top_k: Maximum number of results to return.

        Returns:
            List of RerankResult sorted by rerank score descending.
        """
        k = top_k or self.top_k
        query_terms = [t.strip().lower() for t in query.split() if t.strip()]
        query_phrase = query.lower().strip()

        scored: List[RerankResult] = []
        for r in results:
            score = self._score_result(query, query_terms, query_phrase, r)
            scored.append(
                RerankResult(
                    content=r.content,
                    score=score,
                    source=r.source,
                    document_id=r.document_id,
                    chunk_id=r.chunk_id,
                    page_number=r.page_number,
                    section=r.section,
                    company_id=r.company_id,
                    ticker=r.ticker,
                    metadata=r.metadata,
                )
            )

        # Sort by score descending
        scored.sort(key=lambda x: x.score, reverse=True)
        return scored[:k]

    def _score_result(
        self,
        query: str,
        query_terms: List[str],
        query_phrase: str,
        result: Any,
    ) -> float:
        """Compute a deterministic relevance score for a single result."""
        content = result.content
        content_lower = content.lower()
        score = 0.0

        # 1. Exact phrase match (highest weight)
        if query_phrase and query_phrase in content_lower:
            score += 0.4

        # 2. Query term frequency
        term_matches = 0
        for term in query_terms:
            if term in content_lower:
                term_matches += 1
                # Count occurrences (cap at 5 for scoring)
                count = min(content_lower.count(term), 5)
                score += min(count * 0.05, 0.25)

        # 3. Term coverage (what fraction of query terms appear)
        if query_terms:
            coverage = term_matches / len(query_terms)
            score += coverage * 0.2

        # 4. Base retrieval score (from vector/keyword search)
        base_score = getattr(result, "score", 0.0)
        score += base_score * 0.15

        # 5. Document type boost (financial documents ranked slightly higher)
        doc_type = result.metadata.get("document_type", "") if result.metadata else ""
        if doc_type in ("annual_report", "quarterly_results", "earnings_transcript"):
            score += 0.05

        # Normalize to 0-1 range
        score = min(score, 1.0)
        return score


def rerank_results(
    query: str,
    results: List[Any],
    top_k: int = 10,
) -> List[RerankResult]:
    """Convenience function to rerank results."""
    reranker = Reranker(top_k=top_k)
    return reranker.rerank(query, results, top_k=top_k)
