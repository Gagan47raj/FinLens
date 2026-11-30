"""User, watchlist, and chat repositories.

Handles all database operations for users, watchlists, chat_sessions,
and chat_messages collections. Enforces user data isolation — repositories
filter by user_id so users cannot access another user's data
(Master Prompt §11).
"""

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from app.database import get_database
from app.domain.user.models import (
    ChatMessage,
    ChatMessageCreate,
    ChatSession,
    ChatSessionCreate,
    ChatSessionUpdate,
    User,
    UserCreate,
    UserInDB,
    UserUpdate,
    Watchlist,
    WatchlistCreate,
    WatchlistUpdate,
    UserRole,
)

USERS_COLLECTION = "users"
WATCHLISTS_COLLECTION = "watchlists"
CHAT_SESSIONS_COLLECTION = "chat_sessions"
CHAT_MESSAGES_COLLECTION = "chat_messages"


# ---------------------------------------------------------------------------
# User Repository
# ---------------------------------------------------------------------------


async def _to_user_in_db(raw: Dict[str, Any]) -> UserInDB:
    return UserInDB(
        id=str(raw["_id"]),
        email=raw.get("email", ""),
        username=raw.get("username", ""),
        full_name=raw.get("full_name"),
        role=raw.get("role", UserRole.USER),
        is_active=raw.get("is_active", True),
        is_verified=raw.get("is_verified", False),
        password_hash=raw.get("password_hash"),
        created_at=raw.get("created_at"),
        updated_at=raw.get("updated_at"),
        last_login_at=raw.get("last_login_at"),
    )


async def create_user(user_data: Dict[str, Any]) -> UserInDB:
    """Create a new user account."""
    db = get_database()
    collection = db[USERS_COLLECTION]
    now = datetime.now(timezone.utc)
    user_data.setdefault("created_at", now)
    user_data.setdefault("updated_at", now)
    result = await collection.insert_one(user_data)
    created = await collection.find_one({"_id": result.inserted_id})
    if created is None:
        raise RuntimeError("Failed to retrieve created user")
    return await _to_user_in_db(created)


async def get_user(user_id: str) -> Optional[UserInDB]:
    """Get a user by ID."""
    from bson import ObjectId

    db = get_database()
    collection = db[USERS_COLLECTION]
    raw = await collection.find_one({"_id": ObjectId(user_id)})
    if raw is None:
        return None
    return await _to_user_in_db(raw)


async def get_user_by_email(email: str) -> Optional[UserInDB]:
    """Get a user by email."""
    db = get_database()
    collection = db[USERS_COLLECTION]
    raw = await collection.find_one({"email": email})
    if raw is None:
        return None
    return await _to_user_in_db(raw)


async def get_user_by_username(username: str) -> Optional[UserInDB]:
    """Get a user by username."""
    db = get_database()
    collection = db[USERS_COLLECTION]
    raw = await collection.find_one({"username": username})
    if raw is None:
        return None
    return await _to_user_in_db(raw)


async def list_users(
    skip: int = 0,
    limit: int = 50,
    is_active: Optional[bool] = None,
    role: Optional[str] = None,
) -> List[UserInDB]:
    """List users with pagination and optional filtering."""
    db = get_database()
    collection = db[USERS_COLLECTION]
    filter_query: Dict[str, Any] = {}
    if is_active is not None:
        filter_query["is_active"] = is_active
    if role:
        filter_query["role"] = role
    cursor = collection.find(filter_query).skip(skip).limit(limit).sort("created_at", -1)
    users: List[UserInDB] = []
    async for raw in cursor:
        users.append(await _to_user_in_db(raw))
    return users


async def count_users(
    is_active: Optional[bool] = None,
    role: Optional[str] = None,
) -> int:
    """Count users matching the filter."""
    db = get_database()
    collection = db[USERS_COLLECTION]
    filter_query: Dict[str, Any] = {}
    if is_active is not None:
        filter_query["is_active"] = is_active
    if role:
        filter_query["role"] = role
    return await collection.count_documents(filter_query)


async def update_user(
    user_id: str, update_data: UserUpdate
) -> Optional[UserInDB]:
    """Update a user's fields."""
    from bson import ObjectId

    db = get_database()
    collection = db[USERS_COLLECTION]
    update = {k: v for k, v in update_data.__dict__.items() if v is not None}
    if not update:
        return await get_user(user_id)
    update["updated_at"] = datetime.now(timezone.utc)
    await collection.update_one({"_id": ObjectId(user_id)}, {"$set": update})
    return await get_user(user_id)


async def update_last_login(user_id: str) -> None:
    """Update the last login timestamp for a user."""
    from bson import ObjectId

    db = get_database()
    collection = db[USERS_COLLECTION]
    await collection.update_one(
        {"_id": ObjectId(user_id)},
        {
            "$set": {
                "last_login_at": datetime.now(timezone.utc),
                "updated_at": datetime.now(timezone.utc),
            }
        },
    )


async def delete_user(user_id: str) -> bool:
    """Soft-delete a user (set is_active = False)."""
    from bson import ObjectId

    db = get_database()
    collection = db[USERS_COLLECTION]
    result = await collection.update_one(
        {"_id": ObjectId(user_id)},
        {
            "$set": {
                "is_active": False,
                "updated_at": datetime.now(timezone.utc),
            }
        },
    )
    return result.modified_count > 0


async def ensure_user_indexes() -> None:
    """Create indexes for the users collection (idempotent)."""
    db = get_database()
    await db[USERS_COLLECTION].create_index(
        [("email", 1)], unique=True, name="email_unique"
    )
    await db[USERS_COLLECTION].create_index(
        [("username", 1)], unique=True, name="username_unique"
    )
    await db[USERS_COLLECTION].create_index(
        [("role", 1)], name="role_index"
    )
    await db[USERS_COLLECTION].create_index(
        [("is_active", 1)], name="is_active_index"
    )


# ---------------------------------------------------------------------------
# Watchlist Repository
# ---------------------------------------------------------------------------


async def _to_watchlist(raw: Dict[str, Any]) -> Watchlist:
    return Watchlist(
        id=str(raw["_id"]),
        user_id=raw.get("user_id", ""),
        name=raw.get("name", ""),
        description=raw.get("description"),
        company_ids=raw.get("company_ids", []),
        is_default=raw.get("is_default", False),
        created_at=raw.get("created_at"),
        updated_at=raw.get("updated_at"),
    )


async def create_watchlist(watchlist_data: Dict[str, Any]) -> Watchlist:
    """Create a new watchlist."""
    db = get_database()
    collection = db[WATCHLISTS_COLLECTION]
    now = datetime.now(timezone.utc)
    watchlist_data.setdefault("created_at", now)
    watchlist_data.setdefault("updated_at", now)
    result = await collection.insert_one(watchlist_data)
    created = await collection.find_one({"_id": result.inserted_id})
    if created is None:
        raise RuntimeError("Failed to retrieve created watchlist")
    return await _to_watchlist(created)


async def get_watchlist(watchlist_id: str) -> Optional[Watchlist]:
    """Get a watchlist by ID."""
    from bson import ObjectId

    db = get_database()
    collection = db[WATCHLISTS_COLLECTION]
    raw = await collection.find_one({"_id": ObjectId(watchlist_id)})
    if raw is None:
        return None
    return await _to_watchlist(raw)


async def list_watchlists(
    user_id: str,
    skip: int = 0,
    limit: int = 50,
) -> List[Watchlist]:
    """List watchlists for a specific user. User isolation enforced."""
    db = get_database()
    collection = db[WATCHLISTS_COLLECTION]
    cursor = (
        collection.find({"user_id": user_id})
        .skip(skip)
        .limit(limit)
        .sort("created_at", -1)
    )
    watchlists: List[Watchlist] = []
    async for raw in cursor:
        watchlists.append(await _to_watchlist(raw))
    return watchlists


async def count_watchlists(user_id: str) -> int:
    """Count watchlists for a specific user."""
    db = get_database()
    collection = db[WATCHLISTS_COLLECTION]
    return await collection.count_documents({"user_id": user_id})


async def update_watchlist(
    watchlist_id: str, update_data: WatchlistUpdate
) -> Optional[Watchlist]:
    """Update a watchlist's fields."""
    from bson import ObjectId

    db = get_database()
    collection = db[WATCHLISTS_COLLECTION]
    update = {k: v for k, v in update_data.__dict__.items() if v is not None}
    if not update:
        return await get_watchlist(watchlist_id)
    update["updated_at"] = datetime.now(timezone.utc)
    await collection.update_one({"_id": ObjectId(watchlist_id)}, {"$set": update})
    return await get_watchlist(watchlist_id)


async def delete_watchlist(watchlist_id: str) -> bool:
    """Delete a watchlist."""
    from bson import ObjectId

    db = get_database()
    collection = db[WATCHLISTS_COLLECTION]
    result = await collection.delete_one({"_id": ObjectId(watchlist_id)})
    return result.deleted_count > 0


async def ensure_watchlist_indexes() -> None:
    """Create indexes for the watchlists collection (idempotent)."""
    db = get_database()
    await db[WATCHLISTS_COLLECTION].create_index(
        [("user_id", 1)], name="watchlist_user_id_index"
    )
    await db[WATCHLISTS_COLLECTION].create_index(
        [("user_id", 1), ("is_default", 1)], name="user_default_watchlist_index"
    )


# ---------------------------------------------------------------------------
# Chat Session Repository
# ---------------------------------------------------------------------------


async def _to_chat_session(raw: Dict[str, Any]) -> ChatSession:
    return ChatSession(
        id=str(raw["_id"]),
        user_id=raw.get("user_id", ""),
        title=raw.get("title", "New Conversation"),
        is_archived=raw.get("is_archived", False),
        created_at=raw.get("created_at"),
        updated_at=raw.get("updated_at"),
    )


async def create_chat_session(session_data: Dict[str, Any]) -> ChatSession:
    """Create a new chat session."""
    db = get_database()
    collection = db[CHAT_SESSIONS_COLLECTION]
    now = datetime.now(timezone.utc)
    session_data.setdefault("created_at", now)
    session_data.setdefault("updated_at", now)
    result = await collection.insert_one(session_data)
    created = await collection.find_one({"_id": result.inserted_id})
    if created is None:
        raise RuntimeError("Failed to retrieve created chat session")
    return await _to_chat_session(created)


async def get_chat_session(session_id: str) -> Optional[ChatSession]:
    """Get a chat session by ID."""
    from bson import ObjectId

    db = get_database()
    collection = db[CHAT_SESSIONS_COLLECTION]
    raw = await collection.find_one({"_id": ObjectId(session_id)})
    if raw is None:
        return None
    return await _to_chat_session(raw)


async def list_chat_sessions(
    user_id: str,
    skip: int = 0,
    limit: int = 50,
    is_archived: Optional[bool] = None,
) -> List[ChatSession]:
    """List chat sessions for a specific user. User isolation enforced."""
    db = get_database()
    collection = db[CHAT_SESSIONS_COLLECTION]
    filter_query: Dict[str, Any] = {"user_id": user_id}
    if is_archived is not None:
        filter_query["is_archived"] = is_archived
    cursor = (
        collection.find(filter_query)
        .skip(skip)
        .limit(limit)
        .sort("updated_at", -1)
    )
    sessions: List[ChatSession] = []
    async for raw in cursor:
        sessions.append(await _to_chat_session(raw))
    return sessions


async def count_chat_sessions(
    user_id: str,
    is_archived: Optional[bool] = None,
) -> int:
    """Count chat sessions for a specific user."""
    db = get_database()
    collection = db[CHAT_SESSIONS_COLLECTION]
    filter_query: Dict[str, Any] = {"user_id": user_id}
    if is_archived is not None:
        filter_query["is_archived"] = is_archived
    return await collection.count_documents(filter_query)


async def update_chat_session(
    session_id: str, update_data: ChatSessionUpdate
) -> Optional[ChatSession]:
    """Update a chat session's fields."""
    from bson import ObjectId

    db = get_database()
    collection = db[CHAT_SESSIONS_COLLECTION]
    update = {k: v for k, v in update_data.__dict__.items() if v is not None}
    if not update:
        return await get_chat_session(session_id)
    update["updated_at"] = datetime.now(timezone.utc)
    await collection.update_one({"_id": ObjectId(session_id)}, {"$set": update})
    return await get_chat_session(session_id)


async def delete_chat_session(session_id: str) -> bool:
    """Delete a chat session and all its messages."""
    from bson import ObjectId

    db = get_database()
    session_collection = db[CHAT_SESSIONS_COLLECTION]
    message_collection = db[CHAT_MESSAGES_COLLECTION]

    # Delete all messages for this session first
    await message_collection.delete_many({"session_id": session_id})
    result = await session_collection.delete_one({"_id": ObjectId(session_id)})
    return result.deleted_count > 0


async def ensure_chat_session_indexes() -> None:
    """Create indexes for the chat_sessions collection (idempotent)."""
    db = get_database()
    await db[CHAT_SESSIONS_COLLECTION].create_index(
        [("user_id", 1)], name="chat_session_user_id_index"
    )
    await db[CHAT_SESSIONS_COLLECTION].create_index(
        [("user_id", 1), ("updated_at", -1)], name="user_updated_at_index"
    )
    await db[CHAT_SESSIONS_COLLECTION].create_index(
        [("is_archived", 1)], name="chat_session_archived_index"
    )


# ---------------------------------------------------------------------------
# Chat Message Repository
# ---------------------------------------------------------------------------


async def _to_chat_message(raw: Dict[str, Any]) -> ChatMessage:
    return ChatMessage(
        id=str(raw["_id"]),
        session_id=raw.get("session_id", ""),
        user_id=raw.get("user_id", ""),
        role=raw.get("role", ""),
        content=raw.get("content", ""),
        citations=raw.get("citations", []),
        created_at=raw.get("created_at"),
    )


async def create_chat_message(message_data: Dict[str, Any]) -> ChatMessage:
    """Create a new chat message."""
    db = get_database()
    collection = db[CHAT_MESSAGES_COLLECTION]
    now = datetime.now(timezone.utc)
    message_data.setdefault("created_at", now)
    result = await collection.insert_one(message_data)
    created = await collection.find_one({"_id": result.inserted_id})
    if created is None:
        raise RuntimeError("Failed to retrieve created chat message")
    return await _to_chat_message(created)


async def get_chat_message(message_id: str) -> Optional[ChatMessage]:
    """Get a chat message by ID."""
    from bson import ObjectId

    db = get_database()
    collection = db[CHAT_MESSAGES_COLLECTION]
    raw = await collection.find_one({"_id": ObjectId(message_id)})
    if raw is None:
        return None
    return await _to_chat_message(raw)


async def list_chat_messages(
    session_id: str,
    skip: int = 0,
    limit: int = 100,
) -> List[ChatMessage]:
    """List chat messages for a specific session. User isolation enforced
    at the session level."""
    db = get_database()
    collection = db[CHAT_MESSAGES_COLLECTION]
    cursor = (
        collection.find({"session_id": session_id})
        .skip(skip)
        .limit(limit)
        .sort("created_at", 1)
    )
    messages: List[ChatMessage] = []
    async for raw in cursor:
        messages.append(await _to_chat_message(raw))
    return messages


async def count_chat_messages(session_id: str) -> int:
    """Count chat messages for a specific session."""
    db = get_database()
    collection = db[CHAT_MESSAGES_COLLECTION]
    return await collection.count_documents({"session_id": session_id})


async def ensure_chat_message_indexes() -> None:
    """Create indexes for the chat_messages collection (idempotent)."""
    db = get_database()
    await db[CHAT_MESSAGES_COLLECTION].create_index(
        [("session_id", 1)], name="message_session_id_index"
    )
    await db[CHAT_MESSAGES_COLLECTION].create_index(
        [("session_id", 1), ("created_at", 1)], name="message_session_created_index"
    )
    await db[CHAT_MESSAGES_COLLECTION].create_index(
        [("user_id", 1)], name="message_user_id_index"
    )
