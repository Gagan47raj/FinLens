"""Tests for document management endpoints."""

import io
import pytest


@pytest.mark.asyncio
async def test_upload_document(client):
    """POST /api/v1/documents/upload - upload and process a document."""
    # Create a simple text file
    content = b"Reliance Industries Limited Annual Report FY2024\nRevenue: 100000 INR_CR\nNet Profit: 15000 INR_CR"
    files = {"file": ("test_report.txt", io.BytesIO(content), "text/plain")}
    data = {
        "company_id": "REL001",
        "ticker": "RELIANCE",
        "title": "Reliance Annual Report FY2024",
        "document_type": "annual_report",
        "source": "upload",
    }

    response = await client.post(
        "/api/v1/documents/upload",
        files=files,
        data=data,
    )
    assert response.status_code == 201
    result = response.json()
    assert result["success"] is True
    assert "document_id" in result
    assert result["chunks_created"] > 0


@pytest.mark.asyncio
async def test_upload_unsupported_file_type(client):
    """Upload with unsupported file type returns 400."""
    content = b"fake content"
    files = {"file": ("test.exe", io.BytesIO(content), "application/octet-stream")}
    data = {
        "company_id": "REL001",
        "ticker": "RELIANCE",
        "title": "Test",
        "source": "upload",
    }

    response = await client.post(
        "/api/v1/documents/upload",
        files=files,
        data=data,
    )
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_list_documents(client):
    """GET /api/v1/documents - list documents with pagination."""
    # First upload a document
    content = b"Test document content for listing"
    files = {"file": ("test.txt", io.BytesIO(content), "text/plain")}
    data = {
        "company_id": "REL001",
        "ticker": "RELIANCE",
        "title": "Test Document",
        "source": "upload",
    }
    await client.post("/api/v1/documents/upload", files=files, data=data)

    # List documents
    response = await client.get("/api/v1/documents?company_id=REL001")
    assert response.status_code == 200
    result = response.json()
    assert "items" in result
    assert "total" in result
    assert result["total"] >= 1


@pytest.mark.asyncio
async def test_get_document(client):
    """GET /api/v1/documents/{document_id} - get document with chunks."""
    # Upload a document
    content = b"Test document content for retrieval\nLine 2 of the document"
    files = {"file": ("retrieve.txt", io.BytesIO(content), "text/plain")}
    data = {
        "company_id": "TCS001",
        "ticker": "TCS",
        "title": "TCS Document",
        "source": "upload",
    }
    upload_resp = await client.post(
        "/api/v1/documents/upload", files=files, data=data
    )
    document_id = upload_resp.json()["document_id"]

    # Get the document
    response = await client.get(f"/api/v1/documents/{document_id}")
    assert response.status_code == 200
    result = response.json()
    assert result["id"] == document_id
    assert result["title"] == "TCS Document"
    assert result["ticker"] == "TCS"
    assert "chunks" in result
    assert result["chunk_count"] > 0


@pytest.mark.asyncio
async def test_get_document_not_found(client):
    """GET /api/v1/documents/{document_id} returns 404 for unknown ID."""
    response = await client.get("/api/v1/documents/000000000000000000000000")
    assert response.status_code == 404
