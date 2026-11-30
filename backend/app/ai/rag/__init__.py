"""RAG (Retrieval-Augmented Generation) package.

Provides hybrid retrieval (vector + BM25/keyword + metadata filtering),
reranking, and citation generation for source-grounded responses.
"""

from app.ai.rag.chroma import ChromaDBClient
from app.ai.rag.retriever import HybridRetriever, RetrievalResult
from app.ai.rag.reranker import Reranker
from app.ai.rag.citations import CitationGenerator, Citation

__all__ = [
    "ChromaDBClient",
    "HybridRetriever",
    "RetrievalResult",
    "Reranker",
    "CitationGenerator",
    "Citation",
]
