"""Tests for the health endpoint."""

import pytest


@pytest.mark.asyncio
async def test_health(client):
    """GET /api/v1/health should return ok with database connected."""
    response = await client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["database"] == "connected"
    assert data["services"]["api"] == "ok"
    assert data["services"]["mongodb"] == "connected"


@pytest.mark.asyncio
async def test_health_shape(client):
    """Health response contains expected top-level keys."""
    response = await client.get("/api/v1/health")
    data = response.json()
    for key in ("status", "version", "environment", "database", "services"):
        assert key in data
