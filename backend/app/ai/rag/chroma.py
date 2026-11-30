"""ChromaDB client abstraction.

Provides a modular interface to ChromaDB for document embeddings and semantic
retrieval. Designed so another vector database can be integrated later without
rewriting the core application (Master Prompt §3/D).
"""

import logging
from typing import Any, Dict, List, Optional

logger = logging.getLogger("finlens.rag.chroma")


class ChromaDBClient:
    """ChromaDB wrapper for vector storage and similarity search.

    Methods are async-compatible wrappers around ChromaDB's sync API.
    All operations include error handling and graceful degradation when
    ChromaDB is not available.
    """

    def __init__(
        self,
        host: str = "localhost",
        port: int = 8001,
        collection_name: str = "finlens_documents",
    ):
        self.host = host
        self.port = port
        self.collection_name = collection_name
        self._client: Optional[Any] = None
        self._collection: Optional[Any] = None
        self._available = False

    def _ensure_client(self) -> bool:
        """Lazily initialize the ChromaDB client. Returns True if available."""
        if self._client is not None:
            return self._available
        try:
            import chromadb  # type: ignore

            self._client = chromadb.HttpClient(
                host=self.host, port=self.port
            )
            self._collection = self._client.get_or_create_collection(
                name=self.collection_name,
                metadata={"hnsw:space": "cosine"},
            )
            self._available = True
            logger.info("ChromaDB client initialized: %s:%s", self.host, self.port)
        except ImportError:
            logger.warning("chromadb package not installed; vector search disabled")
            self._available = False
        except Exception as exc:
            logger.warning("ChromaDB unavailable: %s", exc)
            self._available = False
        return self._available

    @property
    def available(self) -> bool:
        """Whether ChromaDB is available for vector operations."""
        return self._available or self._ensure_client()

    async def add_embeddings(
        self,
        ids: List[str],
        embeddings: List[List[float]],
        documents: List[str],
        metadatas: Optional[List[Dict[str, Any]]] = None,
    ) -> bool:
        """Add embeddings to the vector store."""
        if not self.available:
            return False
        try:
            self._collection.add(
                ids=ids,
                embeddings=embeddings,
                documents=documents,
                metadatas=metadatas or [{} for _ in ids],
            )
            return True
        except Exception as exc:
            logger.error("Failed to add embeddings: %s", exc)
            return False

    async def query(
        self,
        query_embedding: List[float],
        n_results: int = 10,
        where: Optional[Dict[str, Any]] = None,
    ) -> Optional[Dict[str, Any]]:
        """Query the vector store for similar documents."""
        if not self.available:
            return None
        try:
            results = self._collection.query(
                query_embeddings=[query_embedding],
                n_results=n_results,
                where=where,
            )
            return results
        except Exception as exc:
            logger.error("Vector query failed: %s", exc)
            return None

    async def delete_by_document_id(self, document_id: str) -> bool:
        """Delete all embeddings for a given document."""
        if not self.available:
            return False
        try:
            self._collection.delete(where={"document_id": document_id})
            return True
        except Exception as exc:
            logger.error("Failed to delete embeddings: %s", exc)
            return False
