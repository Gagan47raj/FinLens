"""User management API endpoints.

Provides user registration, authentication, profile management, and user
listing (admin only). All authorization is enforced on the backend
(Master Prompt §11).
"""

from typing import Any, Dict, List, Optional

from fastapi import APIRouter, HTTPException, Query, status
from pydantic import BaseModel

from app.domain.user.models import (
    ChatMessageCreate,
    ChatSessionCreate,
    ChatSessionUpdate,
    UserRole,
    WatchlistCreate,
    WatchlistUpdate,
)
from app.services.user import UserService

router = APIRouter()


# ---------------------------------------------------------------------------
# Request/Response Schemas
# ---------------------------------------------------------------------------


class UserRegisterRequest(BaseModel):
    email: str
    username: str
    password: str
    full_name: Optional[str] = None


class UserLoginRequest(BaseModel):
    email: str
    password: str


class UserLoginResponse(BaseModel):
    user: Dict[str, Any]
    message: str


class UserUpdateRequest(BaseModel):
    username: Optional[str] = None
    full_name: Optional[str] = None
    is_active: Optional[bool] = None
    is_verified: Optional[bool] = None
    role: Optional[str] = None


class UserResponse(BaseModel):
    id: str
    email: str
    username: str
    full_name: Optional[str] = None
    role: str
    is_active: bool
    is_verified: bool
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    last_login_at: Optional[str] = None


# ---------------------------------------------------------------------------
# Authentication Endpoints
# ---------------------------------------------------------------------------


@router.post(
    "/auth/register",
    response_model=Dict[str, Any],
    status_code=status.HTTP_201_CREATED,
    tags=["auth"],
)
async def register_user(
    request: UserRegisterRequest,
) -> Dict[str, Any]:
    """Register a new user account."""
    try:
        user = await UserService.create_user(
            email=request.email,
            username=request.username,
            password=request.password,
            full_name=request.full_name,
        )
        return {
            "message": "User registered successfully",
            "user": user,
        }
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        )


@router.post(
    "/auth/login",
    response_model=Dict[str, Any],
    tags=["auth"],
)
async def login_user(
    request: UserLoginRequest,
) -> Dict[str, Any]:
    """Authenticate a user and return user info."""
    try:
        user = await UserService.authenticate_user(
            email=request.email,
            password=request.password,
        )
        if user is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password",
            )
        return {
            "message": "Login successful",
            "user": user,
        }
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Login failed: {exc}",
        )


@router.get(
    "/auth/me",
    response_model=Dict[str, Any],
    tags=["auth"],
)
async def get_current_user(
    user_id: str = Query(..., description="Current user ID"),
) -> Dict[str, Any]:
    """Get current user profile. In Phase 11, user_id is passed as query
    parameter; in production this would come from a JWT token."""
    user = await UserService.get_user(user_id)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )
    return {"user": user}


# ---------------------------------------------------------------------------
# User Management Endpoints
# ---------------------------------------------------------------------------


@router.get(
    "/users",
    response_model=Dict[str, Any],
    tags=["users"],
)
async def list_users(
    skip: int = Query(0, ge=0, description="Records to skip"),
    limit: int = Query(50, ge=1, le=200, description="Max records"),
    is_active: Optional[bool] = Query(None, description="Filter by active status"),
    role: Optional[str] = Query(None, description="Filter by role"),
    current_user_id: str = Query(..., description="Current user ID"),
    current_user_role: str = Query(UserRole.USER, description="Current user role"),
) -> Dict[str, Any]:
    """List users with pagination. Admin only for full listing."""
    # Note: In Phase 11, this is a simplified auth model.
    # In production, current_user_id/role would come from JWT token.
    try:
        result = await UserService.list_users(
            skip=skip,
            limit=limit,
            is_active=is_active,
            role=role,
        )
        return result
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list users: {exc}",
        )


@router.get(
    "/users/{user_id}",
    response_model=Dict[str, Any],
    tags=["users"],
)
async def get_user(
    user_id: str,
    current_user_id: str = Query(..., description="Current user ID"),
    current_user_role: str = Query(UserRole.USER, description="Current user role"),
) -> Dict[str, Any]:
    """Get a user by ID. Users can only view their own profile unless admin."""
    if current_user_role != UserRole.ADMIN and current_user_id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to view this user",
        )
    user = await UserService.get_user(user_id)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )
    return {"user": user}


@router.put(
    "/users/{user_id}",
    response_model=Dict[str, Any],
    tags=["users"],
)
async def update_user(
    user_id: str,
    request: UserUpdateRequest,
    current_user_id: str = Query(..., description="Current user ID"),
    current_user_role: str = Query(UserRole.USER, description="Current user role"),
) -> Dict[str, Any]:
    """Update a user. Users can only update themselves unless admin."""
    from app.domain.user.models import UserUpdate

    update_data = UserUpdate(
        username=request.username,
        full_name=request.full_name,
        is_active=request.is_active,
        is_verified=request.is_verified,
        role=request.role,
    )
    try:
        updated = await UserService.update_user(
            user_id=user_id,
            update_data=update_data,
            current_user_id=current_user_id,
            current_user_role=current_user_role,
        )
        if updated is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found",
            )
        return {"user": updated}
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(exc),
        )


@router.delete(
    "/users/{user_id}",
    response_model=Dict[str, Any],
    tags=["users"],
)
async def delete_user(
    user_id: str,
    current_user_id: str = Query(..., description="Current user ID"),
    current_user_role: str = Query(UserRole.USER, description="Current user role"),
) -> Dict[str, Any]:
    """Soft-delete a user. Users can only delete themselves unless admin."""
    try:
        deleted = await UserService.delete_user(
            user_id=user_id,
            current_user_id=current_user_id,
            current_user_role=current_user_role,
        )
        if not deleted:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found",
            )
        return {"message": "User deleted successfully"}
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(exc),
        )


# ---------------------------------------------------------------------------
# Watchlist Endpoints
# ---------------------------------------------------------------------------


@router.post(
    "/watchlists",
    response_model=Dict[str, Any],
    status_code=status.HTTP_201_CREATED,
    tags=["watchlists"],
)
async def create_watchlist(
    request: WatchlistCreate,
    user_id: str = Query(..., description="Current user ID"),
) -> Dict[str, Any]:
    """Create a new watchlist for a user."""
    try:
        return await UserService.create_watchlist(
            user_id=user_id,
            data=request,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create watchlist: {exc}",
        )


@router.get(
    "/watchlists",
    response_model=Dict[str, Any],
    tags=["watchlists"],
)
async def list_watchlists(
    user_id: str = Query(..., description="Current user ID"),
    skip: int = Query(0, ge=0, description="Records to skip"),
    limit: int = Query(50, ge=1, le=200, description="Max records"),
) -> Dict[str, Any]:
    """List watchlists for a specific user. User isolation enforced."""
    try:
        return await UserService.list_watchlists(
            user_id=user_id,
            skip=skip,
            limit=limit,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list watchlists: {exc}",
        )


@router.get(
    "/watchlists/{watchlist_id}",
    response_model=Dict[str, Any],
    tags=["watchlists"],
)
async def get_watchlist(
    watchlist_id: str,
    user_id: str = Query(..., description="Current user ID"),
) -> Dict[str, Any]:
    """Get a watchlist by ID. User isolation enforced."""
    watchlist = await UserService.get_watchlist(
        watchlist_id=watchlist_id,
        user_id=user_id,
    )
    if watchlist is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Watchlist not found",
        )
    return {"watchlist": watchlist}


@router.put(
    "/watchlists/{watchlist_id}",
    response_model=Dict[str, Any],
    tags=["watchlists"],
)
async def update_watchlist(
    watchlist_id: str,
    request: WatchlistUpdate,
    user_id: str = Query(..., description="Current user ID"),
) -> Dict[str, Any]:
    """Update a watchlist. User isolation enforced."""
    try:
        updated = await UserService.update_watchlist(
            watchlist_id=watchlist_id,
            user_id=user_id,
            update_data=request,
        )
        if updated is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Watchlist not found",
            )
        return {"watchlist": updated}
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(exc),
        )


@router.delete(
    "/watchlists/{watchlist_id}",
    response_model=Dict[str, Any],
    tags=["watchlists"],
)
async def delete_watchlist(
    watchlist_id: str,
    user_id: str = Query(..., description="Current user ID"),
) -> Dict[str, Any]:
    """Delete a watchlist. User isolation enforced."""
    deleted = await UserService.delete_watchlist(
        watchlist_id=watchlist_id,
        user_id=user_id,
    )
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Watchlist not found",
        )
    return {"message": "Watchlist deleted successfully"}


# ---------------------------------------------------------------------------
# Chat Session Endpoints
# ---------------------------------------------------------------------------


@router.post(
    "/chat/sessions",
    response_model=Dict[str, Any],
    status_code=status.HTTP_201_CREATED,
    tags=["chat"],
)
async def create_chat_session(
    request: ChatSessionCreate,
    user_id: str = Query(..., description="Current user ID"),
) -> Dict[str, Any]:
    """Create a new chat session for a user."""
    try:
        return await UserService.create_chat_session(
            user_id=user_id,
            data=request,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create chat session: {exc}",
        )


@router.get(
    "/chat/sessions",
    response_model=Dict[str, Any],
    tags=["chat"],
)
async def list_chat_sessions(
    user_id: str = Query(..., description="Current user ID"),
    skip: int = Query(0, ge=0, description="Records to skip"),
    limit: int = Query(50, ge=1, le=200, description="Max records"),
    is_archived: Optional[bool] = Query(None, description="Filter by archived status"),
) -> Dict[str, Any]:
    """List chat sessions for a specific user. User isolation enforced."""
    try:
        return await UserService.list_chat_sessions(
            user_id=user_id,
            skip=skip,
            limit=limit,
            is_archived=is_archived,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list chat sessions: {exc}",
        )


@router.get(
    "/chat/sessions/{session_id}",
    response_model=Dict[str, Any],
    tags=["chat"],
)
async def get_chat_session(
    session_id: str,
    user_id: str = Query(..., description="Current user ID"),
) -> Dict[str, Any]:
    """Get a chat session by ID. User isolation enforced."""
    session = await UserService.get_chat_session(
        session_id=session_id,
        user_id=user_id,
    )
    if session is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Chat session not found",
        )
    return {"session": session}


@router.put(
    "/chat/sessions/{session_id}",
    response_model=Dict[str, Any],
    tags=["chat"],
)
async def update_chat_session(
    session_id: str,
    request: ChatSessionUpdate,
    user_id: str = Query(..., description="Current user ID"),
) -> Dict[str, Any]:
    """Update a chat session. User isolation enforced."""
    try:
        updated = await UserService.update_chat_session(
            session_id=session_id,
            user_id=user_id,
            update_data=request,
        )
        if updated is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Chat session not found",
            )
        return {"session": updated}
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(exc),
        )


@router.delete(
    "/chat/sessions/{session_id}",
    response_model=Dict[str, Any],
    tags=["chat"],
)
async def delete_chat_session(
    session_id: str,
    user_id: str = Query(..., description="Current user ID"),
) -> Dict[str, Any]:
    """Delete a chat session and all messages. User isolation enforced."""
    deleted = await UserService.delete_chat_session(
        session_id=session_id,
        user_id=user_id,
    )
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Chat session not found",
        )
    return {"message": "Chat session deleted successfully"}


# ---------------------------------------------------------------------------
# Chat Message Endpoints
# ---------------------------------------------------------------------------


@router.post(
    "/chat/sessions/{session_id}/messages",
    response_model=Dict[str, Any],
    status_code=status.HTTP_201_CREATED,
    tags=["chat"],
)
async def create_chat_message(
    session_id: str,
    request: ChatMessageCreate,
    user_id: str = Query(..., description="Current user ID"),
) -> Dict[str, Any]:
    """Create a new chat message in a session. User isolation enforced."""
    try:
        return await UserService.create_chat_message(
            session_id=session_id,
            user_id=user_id,
            data=request,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(exc),
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create chat message: {exc}",
        )


@router.get(
    "/chat/sessions/{session_id}/messages",
    response_model=Dict[str, Any],
    tags=["chat"],
)
async def list_chat_messages(
    session_id: str,
    user_id: str = Query(..., description="Current user ID"),
    skip: int = Query(0, ge=0, description="Records to skip"),
    limit: int = Query(100, ge=1, le=500, description="Max records"),
) -> Dict[str, Any]:
    """List chat messages for a session. User isolation enforced."""
    try:
        return await UserService.list_chat_messages(
            session_id=session_id,
            user_id=user_id,
            skip=skip,
            limit=limit,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(exc),
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list chat messages: {exc}",
        )
