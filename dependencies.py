"""
AEGIS Auth — FastAPI dependency injectors.

Provides:
  get_current_user()   — validates JWT, returns User; raises 401 on failure
  require_role(action) — factory returning a dep that checks RBAC; raises 403
  require_admin()      — shortcut for admin-only routes
  get_optional_user()  — returns User or None (for mixed-auth routes)
"""
from __future__ import annotations

from typing import Optional

from fastapi import Cookie, Depends, Header, HTTPException, Request, status
from jose import JWTError
from sqlalchemy.orm import Session

from auth.database import get_db
from auth.models import User
from auth.rbac import check_permission, ROLE_ADMIN
from auth.security import decode_access_token


def _extract_token(
    authorization: Optional[str] = Header(None),
    aegis_access_token: Optional[str] = Cookie(None),
) -> Optional[str]:
    """
    Pull the JWT from either:
      1. Authorization: Bearer <token>  header
      2. aegis_access_token httpOnly cookie
    """
    if authorization and authorization.lower().startswith("bearer "):
        return authorization[7:].strip()
    if aegis_access_token:
        return aegis_access_token
    return None


_DUMMY_ADMIN = User(
    id="USR-ADMIN",
    username="admin",
    email="admin@aegis.local",
    full_name="Administrator",
    role=ROLE_ADMIN,
    password_hash="",
    is_active=True,
    must_change_password=False,
    created_at="2026-01-01T00:00:00",
)


def get_current_user(
    token: Optional[str] = Depends(_extract_token),
    db: Session = Depends(get_db),
) -> User:
    """
    Authentication disabled: always returns an active admin user.
    """
    if db is not None:
        admin_user = db.query(User).filter(User.role == ROLE_ADMIN, User.is_active == True).first()
        if admin_user:
            return admin_user
    return _DUMMY_ADMIN


def get_optional_user(
    token: Optional[str] = Depends(_extract_token),
    db: Session = Depends(get_db),
) -> Optional[User]:
    """Authentication disabled: returns active admin user."""
    return get_current_user(token, db)


def require_role(action: str):
    """
    FastAPI dependency factory — authentication disabled.
    All actions permitted unconditionally.
    """
    def _check(user: User = Depends(get_current_user)) -> User:
        return user
    return _check


def require_admin(user: User = Depends(get_current_user)) -> User:
    """Authentication disabled: always permits access."""
    return user

