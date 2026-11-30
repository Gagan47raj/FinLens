"""User, watchlist, and chat service layer.

Coordinates repository calls for user management, watchlists, and chat
persistence. Enforces user data isolation — users cannot access another
user's watchlists, conversations, saved reports or personal data
(Master Prompt §11).

All authorization is enforced on the backend — frontend authorization is
never trusted.
"""

from dataclasses import asdict, is_dataclass
import hashlib
import secrets
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from app.domain.user.models import (
    ChatMessage,
    ChatMessageCreate,
    ChatSession,
    ChatSessionCreate,
    ChatSessionUpdate,
    User,
    UserCreate,
    UserInDB,
    UserRole,
    UserUpdate,
    Watchlist,
    WatchlistCreate,
    WatchlistUpdate,
)
from app.repositories import user as user_repo


def _dataclass_to_dict(obj: Any) -> Dict[str, Any]:
    """Convert a dataclass instance to a dict."""
    if is_dataclass(obj):
        return asdict(obj)
    if hasattr(obj, 'model_dump'):
        return obj.model_dump()
    return dict(obj)


class UserService:
    """Service for user management operations."""

    @staticmethod
    def hash_password(password: str) -> str:
        """Hash a password using SHA-256 with salt.

        In production, use bcrypt or argon2 instead.
        """
        salt = secrets.token_hex(16)
        pwd_hash = hashlib.sha256((password + salt).encode()).hexdigest()
        return f"{salt}${pwd_hash}"

    @staticmethod
    def verify_password(plain_password: str, stored_hash: str) -> bool:
        """Verify a password against a stored hash."""
        try:
            salt, pwd_hash = stored_hash.split("$")
            return hashlib.sha256((plain_password + salt).encode()).hexdigest() == pwd_hash
        except ValueError:
            return False

    @staticmethod
    async def create_user(
        email: str,
        username: str,
        password: str,
        full_name: Optional[str] = None,
        role: str = UserRole.USER,
    ) -> Dict[str, Any]:
        """Create a new user account."""
        # Check for existing email/username
        existing_email = await user_repo.get_user_by_email(email)
        if existing_email:
            raise ValueError("Email already registered")

        existing_username = await user_repo.get_user_by_username(username)
        if existing_username:
            raise ValueError("Username already taken")

        password_hash = UserService.hash_password(password)

        user_data = {
            "email": email,
            "username": username,
            "full_name": full_name,
            "role": role,
            "is_active": True,
            "is_verified": False,
            "password_hash": password_hash,
        }
        created = await user_repo.create_user(user_data)
        return {
            "id": created.id,
            "email": created.email,
            "username": created.username,
            "full_name": created.full_name,
            "role": created.role,
            "is_active": created.is_active,
            "is_verified": created.is_verified,
            "created_at": created.created_at.isoformat() if created.created_at else None,
        }

    @staticmethod
    async def authenticate_user(
        email: str,
        password: str,
    ) -> Optional[Dict[str, Any]]:
        """Authenticate a user by email and password.

        Returns user dict on success, None on failure.
        """
        user = await user_repo.get_user_by_email(email)
        if user is None:
            return None
        if not user.is_active:
            return None
        if not UserService.verify_password(password, user.password_hash or ""):
            return None

        # Update last login
        await user_repo.update_last_login(user.id)

        return {
            "id": user.id,
            "email": user.email,
            "username": user.username,
            "full_name": user.full_name,
            "role": user.role,
            "is_active": user.is_active,
            "is_verified": user.is_verified,
        }

    @staticmethod
    async def get_user(user_id: str) -> Optional[Dict[str, Any]]:
        """Get a user by ID."""
        user = await user_repo.get_user(user_id)
        if user is None:
            return None
        return {
            "id": user.id,
            "email": user.email,
            "username": user.username,
            "full_name": user.full_name,
            "role": user.role,
            "is_active": user.is_active,
            "is_verified": user.is_verified,
            "created_at": user.created_at.isoformat() if user.created_at else None,
            "updated_at": user.updated_at.isoformat() if user.updated_at else None,
            "last_login_at": user.last_login_at.isoformat() if user.last_login_at else None,
        }

    @staticmethod
    async def list_users(
        skip: int = 0,
        limit: int = 50,
        is_active: Optional[bool] = None,
        role: Optional[str] = None,
    ) -> Dict[str, Any]:
        """List users with pagination."""
        users = await user_repo.list_users(
            skip=skip, limit=limit, is_active=is_active, role=role
        )
        total = await user_repo.count_users(is_active=is_active, role=role)
        pages = (total + limit - 1) // limit if total else 0
        return {
            "items": [
                {
                    "id": u.id,
                    "email": u.email,
                    "username": u.username,
                    "full_name": u.full_name,
                    "role": u.role,
                    "is_active": u.is_active,
                    "is_verified": u.is_verified,
                    "created_at": u.created_at.isoformat() if u.created_at else None,
                }
                for u in users
            ],
            "total": total,
            "page": skip // limit + 1 if limit else 1,
            "page_size": limit,
            "pages": pages,
        }

    @staticmethod
    async def update_user(
        user_id: str,
        update_data: UserUpdate,
        current_user_id: str,
        current_user_role: str = UserRole.USER,
    ) -> Optional[Dict[str, Any]]:
        """Update a user. Users can only update their own profile;
        admins can update any user."""
        # Authorization: users can only update themselves unless admin
        if current_user_role != UserRole.ADMIN and current_user_id != user_id:
            raise ValueError("Not authorized to update this user")

        user = await user_repo.get_user(user_id)
        if user is None:
            return None

        updated = await user_repo.update_user(user_id, update_data)
        if updated is None:
            return None
        return {
            "id": updated.id,
            "email": updated.email,
            "username": updated.username,
            "full_name": updated.full_name,
            "role": updated.role,
            "is_active": updated.is_active,
            "is_verified": updated.is_verified,
            "created_at": updated.created_at.isoformat() if updated.created_at else None,
            "updated_at": updated.updated_at.isoformat() if updated.updated_at else None,
        }

    @staticmethod
    async def delete_user(
        user_id: str,
        current_user_id: str,
        current_user_role: str = UserRole.USER,
    ) -> bool:
        """Soft-delete a user. Users can only delete themselves unless admin."""
        if current_user_role != UserRole.ADMIN and current_user_id != user_id:
            raise ValueError("Not authorized to delete this user")

        return await user_repo.delete_user(user_id)

    # ------------------------------------------------------------------
    # Watchlist Service
    # ------------------------------------------------------------------

    @staticmethod
    async def create_watchlist(
        user_id: str,
        data: WatchlistCreate,
    ) -> Dict[str, Any]:
        """Create a new watchlist for a user."""
        watchlist_data = {
            **_dataclass_to_dict(data),
            "user_id": user_id,
        }
        created = await user_repo.create_watchlist(watchlist_data)
        return {
            "id": created.id,
            "user_id": created.user_id,
            "name": created.name,
            "description": created.description,
            "company_ids": created.company_ids,
            "is_default": created.is_default,
            "created_at": created.created_at.isoformat() if created.created_at else None,
            "updated_at": created.updated_at.isoformat() if created.updated_at else None,
        }

    @staticmethod
    async def list_watchlists(
        user_id: str,
        skip: int = 0,
        limit: int = 50,
    ) -> Dict[str, Any]:
        """List watchlists for a specific user. User isolation enforced."""
        watchlists = await user_repo.list_watchlists(
            user_id=user_id, skip=skip, limit=limit
        )
        total = await user_repo.count_watchlists(user_id=user_id)
        pages = (total + limit - 1) // limit if total else 0
        return {
            "items": [
                {
                    "id": w.id,
                    "user_id": w.user_id,
                    "name": w.name,
                    "description": w.description,
                    "company_ids": w.company_ids,
                    "is_default": w.is_default,
                    "created_at": w.created_at.isoformat() if w.created_at else None,
                    "updated_at": w.updated_at.isoformat() if w.updated_at else None,
                }
                for w in watchlists
            ],
            "total": total,
            "page": skip // limit + 1 if limit else 1,
            "page_size": limit,
            "pages": pages,
        }

    @staticmethod
    async def get_watchlist(
        watchlist_id: str,
        user_id: str,
    ) -> Optional[Dict[str, Any]]:
        """Get a watchlist by ID. User isolation enforced."""
        watchlist = await user_repo.get_watchlist(watchlist_id)
        if watchlist is None:
            return None
        if watchlist.user_id != user_id:
            return None  # User isolation
        return {
            "id": watchlist.id,
            "user_id": watchlist.user_id,
            "name": watchlist.name,
            "description": watchlist.description,
            "company_ids": watchlist.company_ids,
            "is_default": watchlist.is_default,
            "created_at": watchlist.created_at.isoformat() if watchlist.created_at else None,
            "updated_at": watchlist.updated_at.isoformat() if watchlist.updated_at else None,
        }

    @staticmethod
    async def update_watchlist(
        watchlist_id: str,
        user_id: str,
        update_data: WatchlistUpdate,
    ) -> Optional[Dict[str, Any]]:
        """Update a watchlist. User isolation enforced."""
        watchlist = await user_repo.get_watchlist(watchlist_id)
        if watchlist is None:
            return None
        if watchlist.user_id != user_id:
            return None  # User isolation

        updated = await user_repo.update_watchlist(watchlist_id, update_data)
        if updated is None:
            return None
        return {
            "id": updated.id,
            "user_id": updated.user_id,
            "name": updated.name,
            "description": updated.description,
            "company_ids": updated.company_ids,
            "is_default": updated.is_default,
            "created_at": updated.created_at.isoformat() if updated.created_at else None,
            "updated_at": updated.updated_at.isoformat() if updated.updated_at else None,
        }

    @staticmethod
    async def delete_watchlist(
        watchlist_id: str,
        user_id: str,
    ) -> bool:
        """Delete a watchlist. User isolation enforced."""
        watchlist = await user_repo.get_watchlist(watchlist_id)
        if watchlist is None:
            return False
        if watchlist.user_id != user_id:
            return False  # User isolation

        return await user_repo.delete_watchlist(watchlist_id)

    # ------------------------------------------------------------------
    # Chat Session Service
    # ------------------------------------------------------------------

    @staticmethod
    async def create_chat_session(
        user_id: str,
        data: ChatSessionCreate,
    ) -> Dict[str, Any]:
        """Create a new chat session for a user."""
        session_data = {
            **_dataclass_to_dict(data),
            "user_id": user_id,
        }
        created = await user_repo.create_chat_session(session_data)
        return {
            "id": created.id,
            "user_id": created.user_id,
            "title": created.title,
            "is_archived": created.is_archived,
            "created_at": created.created_at.isoformat() if created.created_at else None,
            "updated_at": created.updated_at.isoformat() if created.updated_at else None,
        }

    @staticmethod
    async def list_chat_sessions(
        user_id: str,
        skip: int = 0,
        limit: int = 50,
        is_archived: Optional[bool] = None,
    ) -> Dict[str, Any]:
        """List chat sessions for a specific user. User isolation enforced."""
        sessions = await user_repo.list_chat_sessions(
            user_id=user_id, skip=skip, limit=limit, is_archived=is_archived
        )
        total = await user_repo.count_chat_sessions(
            user_id=user_id, is_archived=is_archived
        )
        pages = (total + limit - 1) // limit if total else 0
        return {
            "items": [
                {
                    "id": s.id,
                    "user_id": s.user_id,
                    "title": s.title,
                    "is_archived": s.is_archived,
                    "created_at": s.created_at.isoformat() if s.created_at else None,
                    "updated_at": s.updated_at.isoformat() if s.updated_at else None,
                }
                for s in sessions
            ],
            "total": total,
            "page": skip // limit + 1 if limit else 1,
            "page_size": limit,
            "pages": pages,
        }

    @staticmethod
    async def get_chat_session(
        session_id: str,
        user_id: str,
    ) -> Optional[Dict[str, Any]]:
        """Get a chat session by ID. User isolation enforced."""
        session = await user_repo.get_chat_session(session_id)
        if session is None:
            return None
        if session.user_id != user_id:
            return None  # User isolation
        return {
            "id": session.id,
            "user_id": session.user_id,
            "title": session.title,
            "is_archived": session.is_archived,
            "created_at": session.created_at.isoformat() if session.created_at else None,
            "updated_at": session.updated_at.isoformat() if session.updated_at else None,
        }

    @staticmethod
    async def update_chat_session(
        session_id: str,
        user_id: str,
        update_data: ChatSessionUpdate,
    ) -> Optional[Dict[str, Any]]:
        """Update a chat session. User isolation enforced."""
        session = await user_repo.get_chat_session(session_id)
        if session is None:
            return None
        if session.user_id != user_id:
            return None  # User isolation

        updated = await user_repo.update_chat_session(session_id, update_data)
        if updated is None:
            return None
        return {
            "id": updated.id,
            "user_id": updated.user_id,
            "title": updated.title,
            "is_archived": updated.is_archived,
            "created_at": updated.created_at.isoformat() if updated.created_at else None,
            "updated_at": updated.updated_at.isoformat() if updated.updated_at else None,
        }

    @staticmethod
    async def delete_chat_session(
        session_id: str,
        user_id: str,
    ) -> bool:
        """Delete a chat session and all messages. User isolation enforced."""
        session = await user_repo.get_chat_session(session_id)
        if session is None:
            return False
        if session.user_id != user_id:
            return False  # User isolation

        return await user_repo.delete_chat_session(session_id)

    # ------------------------------------------------------------------
    # Chat Message Service
    # ------------------------------------------------------------------

    @staticmethod
    async def create_chat_message(
        session_id: str,
        user_id: str,
        data: ChatMessageCreate,
    ) -> Dict[str, Any]:
        """Create a new chat message in a session. User isolation enforced."""
        # Verify session ownership
        session = await user_repo.get_chat_session(session_id)
        if session is None:
            raise ValueError("Session not found")
        if session.user_id != user_id:
            raise ValueError("Not authorized to post to this session")

        message_data = {
            **_dataclass_to_dict(data),
            "session_id": session_id,
            "user_id": user_id,
        }
        created = await user_repo.create_chat_message(message_data)
        return {
            "id": created.id,
            "session_id": created.session_id,
            "user_id": created.user_id,
            "role": created.role,
            "content": created.content,
            "citations": created.citations,
            "created_at": created.created_at.isoformat() if created.created_at else None,
        }

    @staticmethod
    async def list_chat_messages(
        session_id: str,
        user_id: str,
        skip: int = 0,
        limit: int = 100,
    ) -> Dict[str, Any]:
        """List chat messages for a session. User isolation enforced."""
        # Verify session ownership
        session = await user_repo.get_chat_session(session_id)
        if session is None:
            raise ValueError("Session not found")
        if session.user_id != user_id:
            raise ValueError("Not authorized to view this session")

        messages = await user_repo.list_chat_messages(
            session_id=session_id, skip=skip, limit=limit
        )
        total = await user_repo.count_chat_messages(session_id=session_id)
        pages = (total + limit - 1) // limit if total else 0
        return {
            "session_id": session_id,
            "items": [
                {
                    "id": m.id,
                    "session_id": m.session_id,
                    "user_id": m.user_id,
                    "role": m.role,
                    "content": m.content,
                    "citations": m.citations,
                    "created_at": m.created_at.isoformat() if m.created_at else None,
                }
                for m in messages
            ],
            "total": total,
            "page": skip // limit + 1 if limit else 1,
            "page_size": limit,
            "pages": pages,
        }
