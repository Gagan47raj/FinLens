"""User domain models.

Represents user accounts, watchlists, and chat sessions/messages.
All data enforces user isolation — users cannot access another user's
watchlists, conversations, saved reports or personal data
(Master Prompt §11).
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional


@dataclass
class UserRole:
    """User role constants."""

    USER = "user"
    ADMIN = "admin"


@dataclass
class User:
    """User account model."""

    id: Optional[str] = None
    email: str = ""
    username: str = ""
    full_name: Optional[str] = None
    role: str = UserRole.USER
    is_active: bool = True
    is_verified: bool = False
    password_hash: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    last_login_at: Optional[datetime] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "email": self.email,
            "username": self.username,
            "full_name": self.full_name,
            "role": self.role,
            "is_active": self.is_active,
            "is_verified": self.is_verified,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "last_login_at": self.last_login_at.isoformat() if self.last_login_at else None,
        }

    def to_public_dict(self) -> Dict[str, Any]:
        """Return public-safe representation (no password hash)."""
        return {
            "id": self.id,
            "email": self.email,
            "username": self.username,
            "full_name": self.full_name,
            "role": self.role,
            "is_active": self.is_active,
            "is_verified": self.is_verified,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "last_login_at": self.last_login_at.isoformat() if self.last_login_at else None,
        }


@dataclass
class UserCreate:
    """Fields required to create a user."""

    email: str
    username: str
    full_name: Optional[str] = None
    password: str = ""
    role: str = UserRole.USER


@dataclass
class UserUpdate:
    """Updatable user fields (all optional)."""

    username: Optional[str] = None
    full_name: Optional[str] = None
    is_active: Optional[bool] = None
    is_verified: Optional[bool] = None
    role: Optional[str] = None


@dataclass
class UserInDB(User):
    """User as stored in the database (includes password hash)."""

    id: str
    created_at: datetime
    updated_at: datetime


@dataclass
class Watchlist:
    """User watchlist model.

    Each watchlist belongs to a single user and contains company tickers.
    User isolation: users cannot access another user's watchlists.
    """

    id: Optional[str] = None
    user_id: str = ""
    name: str = ""
    description: Optional[str] = None
    company_ids: List[str] = field(default_factory=list)  # internal company IDs
    is_default: bool = False
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "name": self.name,
            "description": self.description,
            "company_ids": self.company_ids,
            "is_default": self.is_default,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


@dataclass
class WatchlistCreate:
    """Fields required to create a watchlist."""

    name: str
    description: Optional[str] = None
    company_ids: List[str] = field(default_factory=list)
    is_default: bool = False


@dataclass
class WatchlistUpdate:
    """Updatable watchlist fields (all optional)."""

    name: Optional[str] = None
    description: Optional[str] = None
    company_ids: Optional[List[str]] = None
    is_default: Optional[bool] = None


@dataclass
class ChatSession:
    """Chat session model.

    Each session belongs to a single user. User isolation enforced.
    """

    id: Optional[str] = None
    user_id: str = ""
    title: str = "New Conversation"
    is_archived: bool = False
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "title": self.title,
            "is_archived": self.is_archived,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


@dataclass
class ChatSessionCreate:
    """Fields required to create a chat session."""

    title: Optional[str] = "New Conversation"


@dataclass
class ChatSessionUpdate:
    """Updatable chat session fields (all optional)."""

    title: Optional[str] = None
    is_archived: Optional[bool] = None


@dataclass
class ChatMessage:
    """Chat message model.

    Each message belongs to a chat session (and thus a user).
    User isolation enforced through session ownership.
    """

    id: Optional[str] = None
    session_id: str = ""
    user_id: str = ""
    role: str = ""  # "user" or "assistant"
    content: str = ""
    citations: List[Dict[str, Any]] = field(default_factory=list)
    created_at: Optional[datetime] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "session_id": self.session_id,
            "user_id": self.user_id,
            "role": self.role,
            "content": self.content,
            "citations": self.citations,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


@dataclass
class ChatMessageCreate:
    """Fields required to create a chat message."""

    session_id: str
    user_id: str
    role: str
    content: str
    citations: List[Dict[str, Any]] = field(default_factory=list)
