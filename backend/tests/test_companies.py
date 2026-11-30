"""Tests for company endpoints."""

import pytest


@pytest.mark.asyncio
async def test_seed_companies(client):
    """POST /api/v1/companies/seed inserts the initial 10 companies."""
    response = await client.post("/api/v1/companies/seed")
    assert response.status_code == 201
    data = response.json()
    assert len(data) == 10
    tickers = {item["ticker"] for item in data}
    expected = {
        "RELIANCE", "TCS", "INFY", "HDFCBANK", "ICICIBANK",
        "LT", "ITC", "SUNPHARMA", "BHARTIARTL", "ASIANPAINT",
    }
    assert tickers == expected


@pytest.mark.asyncio
async def test_seed_companies_idempotent(client):
    """Seeding twice should not duplicate companies."""
    await client.post("/api/v1/companies/seed")
    response = await client.post("/api/v1/companies/seed")
    assert response.status_code == 201
    assert len(response.json()) == 0  # nothing new inserted


@pytest.mark.asyncio
async def test_list_companies(client):
    """GET /api/v1/companies returns paginated companies."""
    await client.post("/api/v1/companies/seed")
    response = await client.get("/api/v1/companies?limit=5")
    assert response.status_code == 200
    data = response.json()
    assert "items" in data
    assert "total" in data
    assert "page" in data
    assert "page_size" in data
    assert "pages" in data
    assert len(data["items"]) <= 5
    assert data["total"] == 10


@pytest.mark.asyncio
async def test_get_company(client):
    """GET /api/v1/companies/{ticker} returns a single company."""
    await client.post("/api/v1/companies/seed")
    response = await client.get("/api/v1/companies/RELIANCE")
    assert response.status_code == 200
    data = response.json()
    assert data["ticker"] == "RELIANCE"
    assert data["name"] == "Reliance Industries Limited"
    assert data["exchange"] == "NSE"
    assert data["sector"] == "Energy"


@pytest.mark.asyncio
async def test_get_company_not_found(client):
    """GET /api/v1/companies/{ticker} returns 404 for unknown ticker."""
    response = await client.get("/api/v1/companies/NOSUCHTICKER")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_create_and_delete_company(client):
    """POST then DELETE a company works end to end."""
    new_company = {
        "company_id": "TEST001",
        "name": "Test Company Limited",
        "ticker": "TESTCO",
        "exchange": "NSE",
        "sector": "Technology",
        "industry": "Software",
        "is_active": True,
    }
    create_resp = await client.post("/api/v1/companies", json=new_company)
    assert create_resp.status_code == 201
    created = create_resp.json()
    assert created["ticker"] == "TESTCO"

    # Fetch it back
    get_resp = await client.get("/api/v1/companies/TESTCO")
    assert get_resp.status_code == 200
    assert get_resp.json()["name"] == "Test Company Limited"

    # Delete (soft delete) using the internal company_id
    del_resp = await client.delete(f"/api/v1/companies/{created['company_id']}")
    assert del_resp.status_code == 204

    # Listing active companies should exclude it
    list_resp = await client.get("/api/v1/companies?is_active=true")
    tickers = {c["ticker"] for c in list_resp.json()["items"]}
    assert "TESTCO" not in tickers
