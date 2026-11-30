"""MongoDB database connection and dependency.

Uses Motor (async MongoDB driver) for non-blocking database operations.
Avoids deprecated synchronous pymongo patterns in the async API layer.
"""

from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase

from app.core.config import settings

_client: AsyncIOMotorClient | None = None
_database: AsyncIOMotorDatabase | None = None


async def connect_to_mongo() -> None:
    """Create the Motor client and connect to MongoDB."""
    global _client, _database
    _client = AsyncIOMotorClient(
        settings.MONGODB_URL,
        serverSelectionTimeoutMS=5000,
    )
    _database = _client[settings.MONGODB_DB_NAME]
    # Verify connectivity
    await _client.admin.command("ping")


async def close_mongo_connection() -> None:
    """Close the MongoDB client connection."""
    global _client, _database
    if _client is not None:
        _client.close()
        _client = None
        _database = None


def get_database() -> AsyncIOMotorDatabase:
    """Return the connected MongoDB database instance.

    Raises RuntimeError if the database has not been connected yet.
    """
    if _database is None:
        raise RuntimeError(
            "Database is not connected. Call connect_to_mongo() first."
        )
    return _database
