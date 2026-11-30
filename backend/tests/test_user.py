"""Tests for user management, watchlists, and chat endpoints."""

import pytest


# ---------------------------------------------------------------------------
# User Registration & Authentication Tests
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_register_user(client):
    """POST /api/v1/auth/register creates a new user."""
    response = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "test@example.com",
            "username": "testuser",
            "password": "securepass123",
            "full_name": "Test User",
        },
    )
    assert response.status_code == 201
    data = response.json()
    assert "user" in data
    assert data["user"]["email"] == "test@example.com"
    assert data["user"]["username"] == "testuser"
    assert data["user"]["role"] == "user"
    assert "id" in data["user"]


@pytest.mark.asyncio
async def test_register_duplicate_email(client):
    """POST /api/v1/auth/register with duplicate email returns 400."""
    await client.post(
        "/api/v1/auth/register",
        json={
            "email": "dup@example.com",
            "username": "dupuser",
            "password": "securepass123",
        },
    )
    response = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "dup@example.com",
            "username": "dupuser2",
            "password": "securepass123",
        },
    )
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_login_user(client):
    """POST /api/v1/auth/login authenticates a user."""
    await client.post(
        "/api/v1/auth/register",
        json={
            "email": "login@example.com",
            "username": "loginuser",
            "password": "securepass123",
        },
    )
    response = await client.post(
        "/api/v1/auth/login",
        json={
            "email": "login@example.com",
            "password": "securepass123",
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["message"] == "Login successful"
    assert data["user"]["email"] == "login@example.com"


@pytest.mark.asyncio
async def test_login_wrong_password(client):
    """POST /api/v1/auth/login with wrong password returns 401."""
    await client.post(
        "/api/v1/auth/register",
        json={
            "email": "wrong@example.com",
            "username": "wronguser",
            "password": "correctpass123",
        },
    )
    response = await client.post(
        "/api/v1/auth/login",
        json={
            "email": "wrong@example.com",
            "password": "wrongpass123",
        },
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_get_current_user(client):
    """GET /api/v1/auth/me returns current user profile."""
    await client.post(
        "/api/v1/auth/register",
        json={
            "email": "me@example.com",
            "username": "meuser",
            "password": "securepass123",
        },
    )
    login_resp = await client.post(
        "/api/v1/auth/login",
        json={
            "email": "me@example.com",
            "password": "securepass123",
        },
    )
    user_id = login_resp.json()["user"]["id"]

    response = await client.get(f"/api/v1/auth/me?user_id={user_id}")
    assert response.status_code == 200
    data = response.json()
    assert data["user"]["email"] == "me@example.com"


# ---------------------------------------------------------------------------
# Watchlist Tests
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_create_watchlist(client):
    """POST /api/v1/watchlists creates a watchlist."""
    # Register user first
    await client.post(
        "/api/v1/auth/register",
        json={
            "email": "watch@example.com",
            "username": "watchuser",
            "password": "securepass123",
        },
    )
    login_resp = await client.post(
        "/api/v1/auth/login",
        json={
            "email": "watch@example.com",
            "password": "securepass123",
        },
    )
    user_id = login_resp.json()["user"]["id"]

    response = await client.post(
        "/api/v1/watchlists",
        params={"user_id": user_id},
        json={
            "name": "Tech Stocks",
            "description": "Tech companies to watch",
            "company_ids": ["TCS001", "INFY001"],
        },
    )
    assert response.status_code == 201
    data = response.json()
    assert data["user_id"] == user_id
    assert data["name"] == "Tech Stocks"
    assert "id" in data


@pytest.mark.asyncio
async def test_list_watchlists(client):
    """GET /api/v1/watchlists lists watchlists for a user."""
    await client.post(
        "/api/v1/auth/register",
        json={
            "email": "watchlist@example.com",
            "username": "watchlistuser",
            "password": "securepass123",
        },
    )
    login_resp = await client.post(
        "/api/v1/auth/login",
        json={
            "email": "watchlist@example.com",
            "password": "securepass123",
        },
    )
    user_id = login_resp.json()["user"]["id"]

    # Create a watchlist first
    await client.post(
        "/api/v1/watchlists",
        params={"user_id": user_id},
        json={
            "name": "My Watchlist",
            "company_ids": ["REL001"],
        },
    )

    response = await client.get(
        f"/api/v1/watchlists?user_id={user_id}"
    )
    assert response.status_code == 200
    data = response.json()
    assert data["total"] >= 1
    assert len(data["items"]) >= 1


@pytest.mark.asyncio
async def test_get_watchlist_user_isolation(client):
    """GET /api/v1/watchlists/{id} enforces user isolation."""
    # Create two users
    await client.post(
        "/api/v1/auth/register",
        json={
            "email": "user1@example.com",
            "username": "user1",
            "password": "pass123",
        },
    )
    await client.post(
        "/api/v1/auth/register",
        json={
            "email": "user2@example.com",
            "username": "user2",
            "password": "pass123",
        },
    )

    login1 = await client.post(
        "/api/v1/auth/login",
        json={"email": "user1@example.com", "password": "pass123"},
    )
    user1_id = login1.json()["user"]["id"]

    login2 = await client.post(
        "/api/v1/auth/login",
        json={"email": "user2@example.com", "password": "pass123"},
    )
    user2_id = login2.json()["user"]["id"]

    # User1 creates a watchlist
    wl_resp = await client.post(
        "/api/v1/watchlists",
        params={"user_id": user1_id},
        json={
            "name": "User1 Watchlist",
            "company_ids": ["REL001"],
        },
    )
    watchlist_id = wl_resp.json()["id"]

    # User2 tries to access User1's watchlist - should fail
    response = await client.get(
        f"/api/v1/watchlists/{watchlist_id}?user_id={user2_id}"
    )
    assert response.status_code == 404


# ---------------------------------------------------------------------------
# Chat Session Tests
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_create_chat_session(client):
    """POST /api/v1/chat/sessions creates a chat session."""
    await client.post(
        "/api/v1/auth/register",
        json={
            "email": "chat@example.com",
            "username": "chatuser",
            "password": "securepass123",
        },
    )
    login_resp = await client.post(
        "/api/v1/auth/login",
        json={
            "email": "chat@example.com",
            "password": "securepass123",
        },
    )
    user_id = login_resp.json()["user"]["id"]

    response = await client.post(
        "/api/v1/chat/sessions",
        params={"user_id": user_id},
        json={
            "title": "My Research Chat",
        },
    )
    assert response.status_code == 201
    data = response.json()
    assert data["user_id"] == user_id
    assert data["title"] == "My Research Chat"
    assert "id" in data


@pytest.mark.asyncio
async def test_list_chat_sessions(client):
    """GET /api/v1/chat/sessions lists sessions for a user."""
    await client.post(
        "/api/v1/auth/register",
        json={
            "email": "chatsession@example.com",
            "username": "chatsessionuser",
            "password": "securepass123",
        },
    )
    login_resp = await client.post(
        "/api/v1/auth/login",
        json={
            "email": "chatsession@example.com",
            "password": "securepass123",
        },
    )
    user_id = login_resp.json()["user"]["id"]

    # Create a session
    await client.post(
        "/api/v1/chat/sessions",
        params={"user_id": user_id},
        json={"title": "Test Session"},
    )

    response = await client.get(
        f"/api/v1/chat/sessions?user_id={user_id}"
    )
    assert response.status_code == 200
    data = response.json()
    assert data["total"] >= 1


@pytest.mark.asyncio
async def test_create_chat_message(client):
    """POST /api/v1/chat/sessions/{id}/messages creates a message."""
    await client.post(
        "/api/v1/auth/register",
        json={
            "email": "chatmsg@example.com",
            "username": "chatmsguser",
            "password": "securepass123",
        },
    )
    login_resp = await client.post(
        "/api/v1/auth/login",
        json={
            "email": "chatmsg@example.com",
            "password": "securepass123",
        },
    )
    user_id = login_resp.json()["user"]["id"]

    # Create session
    session_resp = await client.post(
        "/api/v1/chat/sessions",
        params={"user_id": user_id},
        json={"title": "Message Test"},
    )
    session_id = session_resp.json()["id"]

    # Create message
    response = await client.post(
        f"/api/v1/chat/sessions/{session_id}/messages",
        params={"user_id": user_id, "session_id": session_id},
        json={
            "session_id": session_id,
            "user_id": user_id,
            "role": "user",
            "content": "What is Reliance's ROE?",
        },
    )
    assert response.status_code == 201
    data = response.json()
    assert data["user_id"] == user_id
    assert data["role"] == "user"
    assert data["content"] == "What is Reliance's ROE?"


@pytest.mark.asyncio
async def test_list_chat_messages(client):
    """GET /api/v1/chat/sessions/{id}/messages lists messages."""
    await client.post(
        "/api/v1/auth/register",
        json={
            "email": "chatlist@example.com",
            "username": "chatlistuser",
            "password": "securepass123",
        },
    )
    login_resp = await client.post(
        "/api/v1/auth/login",
        json={
            "email": "chatlist@example.com",
            "password": "securepass123",
        },
    )
    user_id = login_resp.json()["user"]["id"]

    session_resp = await client.post(
        "/api/v1/chat/sessions",
        params={"user_id": user_id},
        json={"title": "Message List Test"},
    )
    session_id = session_resp.json()["id"]

    # Create a message
    await client.post(
        f"/api/v1/chat/sessions/{session_id}/messages",
        params={"user_id": user_id, "session_id": session_id},
        json={
            "session_id": session_id,
            "user_id": user_id,
            "role": "user",
            "content": "Hello",
        },
    )

    response = await client.get(
        f"/api/v1/chat/sessions/{session_id}/messages?user_id={user_id}"
    )
    assert response.status_code == 200
    data = response.json()
    assert data["session_id"] == session_id
    assert len(data["items"]) >= 1


@pytest.mark.asyncio
async def test_chat_message_user_isolation(client):
    """POST /api/v1/chat/sessions/{id}/messages enforces user isolation."""
    # Create two users
    await client.post(
        "/api/v1/auth/register",
        json={
            "email": "chatiso1@example.com",
            "username": "chatiso1",
            "password": "pass123",
        },
    )
    await client.post(
        "/api/v1/auth/register",
        json={
            "email": "chatiso2@example.com",
            "username": "chatiso2",
            "password": "pass123",
        },
    )

    login1 = await client.post(
        "/api/v1/auth/login",
        json={"email": "chatiso1@example.com", "password": "pass123"},
    )
    user1_id = login1.json()["user"]["id"]

    login2 = await client.post(
        "/api/v1/auth/login",
        json={"email": "chatiso2@example.com", "password": "pass123"},
    )
    user2_id = login2.json()["user"]["id"]

    # User1 creates a session
    session_resp = await client.post(
        "/api/v1/chat/sessions",
        params={"user_id": user1_id},
        json={"title": "User1 Session"},
    )
    session_id = session_resp.json()["id"]

    # User2 tries to post to User1's session - should fail
    response = await client.post(
        f"/api/v1/chat/sessions/{session_id}/messages",
        params={"user_id": user2_id, "session_id": session_id},
        json={
            "session_id": session_id,
            "user_id": user2_id,
            "role": "user",
            "content": "Hacking attempt",
        },
    )
    assert response.status_code == 403


# ---------------------------------------------------------------------------
# User Profile Tests
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_get_user_profile(client):
    """GET /api/v1/users/{user_id} returns user profile."""
    await client.post(
        "/api/v1/auth/register",
        json={
            "email": "profile@example.com",
            "username": "profileuser",
            "password": "securepass123",
        },
    )
    login_resp = await client.post(
        "/api/v1/auth/login",
        json={
            "email": "profile@example.com",
            "password": "securepass123",
        },
    )
    user_id = login_resp.json()["user"]["id"]

    response = await client.get(
        f"/api/v1/users/{user_id}?user_id={user_id}&current_user_id={user_id}"
    )
    assert response.status_code == 200
    data = response.json()
    assert data["user"]["email"] == "profile@example.com"


@pytest.mark.asyncio
async def test_user_isolation_get_profile(client):
    """GET /api/v1/users/{user_id} enforces user isolation."""
    await client.post(
        "/api/v1/auth/register",
        json={
            "email": "iso1@example.com",
            "username": "iso1",
            "password": "pass123",
        },
    )
    await client.post(
        "/api/v1/auth/register",
        json={
            "email": "iso2@example.com",
            "username": "iso2",
            "password": "pass123",
        },
    )

    login1 = await client.post(
        "/api/v1/auth/login",
        json={"email": "iso1@example.com", "password": "pass123"},
    )
    user1_id = login1.json()["user"]["id"]

    login2 = await client.post(
        "/api/v1/auth/login",
        json={"email": "iso2@example.com", "password": "pass123"},
    )
    user2_id = login2.json()["user"]["id"]

    # User2 tries to access User1's profile - should fail
    response = await client.get(
        f"/api/v1/users/{user1_id}?user_id={user2_id}&current_user_id={user2_id}&current_user_role=user"
    )
    assert response.status_code == 403
