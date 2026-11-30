"""Pytest configuration and async test client fixture.

Uses a dedicated test database (finlens_test) so tests do not disturb
development data. The FastAPI app lifespan connects to MongoDB, so the
async client fixture starts the app lifespan automatically.
"""

import os
import asyncio
import pytest

# Force a test database before importing the app
os.environ.setdefault("MONGODB_DB_NAME", "finlens_test")
os.environ.setdefault("ENVIRONMENT", "testing")
os.environ.setdefault("DEBUG", "true")

from httpx import ASGITransport, AsyncClient  # noqa: E402

from app.database import connect_to_mongo, close_mongo_connection, get_database  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(scope="session")
def event_loop():
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest.fixture
async def client():
    """Async HTTP client with MongoDB connected for the test duration."""
    await connect_to_mongo()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as ac:
        yield ac
    await close_mongo_connection()


@pytest.fixture(autouse=True)
async def clean_db(client):
    """Clear all test collections before each test for isolation.

    Depends on `client` so MongoDB is connected before clearing.
    """
    db = get_database()
    await db["companies"].delete_many({})
    await db["financial_periods"].delete_many({})
    await db["financial_statements"].delete_many({})
    await db["financial_metrics"].delete_many({})
    await db["ingestion_jobs"].delete_many({})
    await db["documents"].delete_many({})
    await db["document_chunks"].delete_many({})
    await db["users"].delete_many({})
    await db["watchlists"].delete_many({})
    await db["chat_sessions"].delete_many({})
    await db["chat_messages"].delete_many({})
    yield
