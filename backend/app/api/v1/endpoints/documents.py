"""Document management API endpoints."""

import os
import shutil
import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, File, Form, HTTPException, Query, UploadFile, status

from app.domain.document.models import DocumentType
from app.ingestion.pipelines.document import DocumentIngestionPipeline
from app.ingestion.sources.sample import SampleSourceAdapter

router = APIRouter()

# Directory for uploaded documents
UPLOAD_DIR = os.path.join(os.getcwd(), "storage", "documents")
os.makedirs(UPLOAD_DIR, exist_ok=True)


@router.post(
    "/documents/upload",
    response_model=Dict[str, Any],
    status_code=status.HTTP_201_CREATED,
    tags=["documents"],
)
async def upload_document(
    file: UploadFile = File(...),
    company_id: str = Form(...),
    ticker: str = Form(...),
    title: str = Form(...),
    document_type: str = Form(DocumentType.ANNUAL_REPORT),
    financial_year: Optional[int] = Form(None),
    quarter: Optional[int] = Form(None),
    publication_date: Optional[str] = Form(None),
    source: str = Form("upload"),
) -> Dict[str, Any]:
    """Upload and process a financial document.

    The document is saved to storage, text is extracted, it is cleaned,
    chunked, and stored in MongoDB. ChromaDB indexing happens in Phase 6
    (embedding generation).
    """
    # Validate file type
    allowed_extensions = {".pdf", ".txt", ".md", ".html", ".htm"}
    ext = os.path.splitext(file.filename or "")[1].lower()
    if ext not in allowed_extensions:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file type: {ext}. Allowed: {allowed_extensions}",
        )

    # Save file
    file_id = str(uuid.uuid4())
    safe_filename = f"{file_id}{ext}"
    file_path = os.path.join(UPLOAD_DIR, safe_filename)

    try:
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to save file: {exc}",
        )

    # Parse publication date
    pub_date = None
    if publication_date:
        try:
            pub_date = datetime.fromisoformat(publication_date)
        except ValueError:
            pub_date = None

    # Process document
    adapter = SampleSourceAdapter()
    pipeline = DocumentIngestionPipeline(source_adapter=adapter)

    try:
        result = await pipeline.process_document(
            file_path=file_path,
            company_id=company_id,
            ticker=ticker,
            title=title,
            document_type=document_type,
            source=source,
            financial_year=financial_year,
            quarter=quarter,
            publication_date=pub_date,
        )
    except Exception as exc:
        # Clean up file on error
        if os.path.exists(file_path):
            os.remove(file_path)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Document processing failed: {exc}",
        )

    if not result.success:
        if os.path.exists(file_path):
            os.remove(file_path)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"errors": result.errors, "warnings": result.warnings},
        )

    return {
        "document_id": result.document_id,
        "chunks_created": result.chunks_created,
        "success": result.success,
        "warnings": result.warnings,
        "message": "Document uploaded and processed successfully",
    }


@router.get(
    "/documents",
    response_model=Dict[str, Any],
    tags=["documents"],
)
async def list_documents(
    company_id: Optional[str] = Query(None, description="Filter by company ID"),
    ticker: Optional[str] = Query(None, description="Filter by ticker"),
    document_type: Optional[str] = Query(None, description="Filter by document type"),
    status_filter: Optional[str] = Query(
        None, alias="status", description="Filter by processing status"
    ),
    skip: int = Query(0, ge=0, description="Records to skip"),
    limit: int = Query(50, ge=1, le=200, description="Max records"),
) -> Dict[str, Any]:
    """List documents with pagination and filtering."""
    from app.database import get_database

    db = get_database()
    collection = db["documents"]

    filter_query: Dict[str, Any] = {}
    if company_id:
        filter_query["company_id"] = company_id
    if ticker:
        filter_query["ticker"] = ticker.upper()
    if document_type:
        filter_query["document_type"] = document_type
    if status_filter:
        filter_query["status"] = status_filter

    cursor = (
        collection.find(filter_query)
        .skip(skip)
        .limit(limit)
        .sort("created_at", -1)
    )

    items: List[Dict[str, Any]] = []
    async for doc in cursor:
        items.append(
            {
                "id": str(doc["_id"]),
                "company_id": doc.get("company_id"),
                "ticker": doc.get("ticker"),
                "title": doc.get("title"),
                "document_type": doc.get("document_type"),
                "financial_year": doc.get("financial_year"),
                "quarter": doc.get("quarter"),
                "publication_date": doc.get("publication_date").isoformat()
                if hasattr(doc.get("publication_date"), "isoformat")
                else doc.get("publication_date"),
                "source": doc.get("source"),
                "source_document_id": doc.get("source_document_id"),
                "file_size": doc.get("file_size"),
                "page_count": doc.get("page_count"),
                "status": doc.get("status"),
                "created_at": doc.get("created_at").isoformat()
                if hasattr(doc.get("created_at"), "isoformat")
                else doc.get("created_at"),
            }
        )

    total = await collection.count_documents(filter_query)
    pages = (total + limit - 1) // limit if total else 0

    return {
        "items": items,
        "total": total,
        "page": skip // limit + 1 if limit else 1,
        "page_size": limit,
        "pages": pages,
    }


@router.get(
    "/documents/{document_id}",
    response_model=Dict[str, Any],
    tags=["documents"],
)
async def get_document(document_id: str) -> Dict[str, Any]:
    """Get a document by ID."""
    from bson import ObjectId
    from app.database import get_database

    db = get_database()
    collection = db["documents"]

    doc = await collection.find_one({"_id": ObjectId(document_id)})
    if doc is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Document '{document_id}' not found",
        )

    # Get chunks
    chunks_collection = db["document_chunks"]
    chunks: List[Dict[str, Any]] = []
    async for chunk in chunks_collection.find({"document_id": document_id}).sort(
        "chunk_index", 1
    ):
        chunks.append(
            {
                "id": str(chunk["_id"]),
                "chunk_index": chunk.get("chunk_index"),
                "content": chunk.get("content"),
                "page_number": chunk.get("page_number"),
                "section": chunk.get("section"),
            }
        )

    return {
        "id": str(doc["_id"]),
        "company_id": doc.get("company_id"),
        "ticker": doc.get("ticker"),
        "title": doc.get("title"),
        "document_type": doc.get("document_type"),
        "financial_year": doc.get("financial_year"),
        "quarter": doc.get("quarter"),
        "publication_date": doc.get("publication_date").isoformat()
        if hasattr(doc.get("publication_date"), "isoformat")
        else doc.get("publication_date"),
        "source": doc.get("source"),
        "status": doc.get("status"),
        "page_count": doc.get("page_count"),
        "chunks": chunks,
        "chunk_count": len(chunks),
        "created_at": doc.get("created_at").isoformat()
        if hasattr(doc.get("created_at"), "isoformat")
        else doc.get("created_at"),
    }
