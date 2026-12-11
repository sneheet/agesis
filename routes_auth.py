"""
AEGIS Auth — Authentication routes.

Endpoints:
  POST /auth/login     — username + password → JWT access + refresh cookie
  POST /auth/logout    — revoke session, clear cookies
  GET  /auth/me        — return current user profile
  POST /auth/refresh   — exchange refresh cookie for new access token
  POST /auth/change-password — change own password (required on first login)
"""
from __future__ import annotations

import secrets
from datetime import datetime, timezone

from fastapi import APIRouter, Cookie, Depends, HTTPException, Request, Response, status
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from auth.audit import write_audit_event
from auth.database import get_db
from auth.dependencies import get_current_user
from auth.models import Session as SessionModel, User
from auth.rate_limit import check_locked, record_attempt
from auth.security import (
    create_access_token,
    generate_refresh_token,
    hash_password,
    hash_refresh_token,
    refresh_token_expiry_iso,
    verify_password,
)

router = APIRouter(prefix="/auth", tags=["auth"])

_ACCESS_COOKIE  = "aegis_access_token"
_REFRESH_COOKIE = "aegis_refresh_token"


def _utcnow_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _client_ip(request: Request) -> str:
    xff = request.headers.get("X-Forwarded-For")
    if xff:
        return xff.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def _set_cookies(response: Response, access_token: str, refresh_token: str) -> None:
    """Set httpOnly, SameSite=Strict cookies."""
    response.set_cookie(
        key=_ACCESS_COOKIE,
        value=access_token,
        httponly=True,
        samesite="strict",
        secure=False,   # set True when serving over HTTPS
        max_age=3600,   # 60 minutes
        path="/",
    )
    response.set_cookie(
        key=_REFRESH_COOKIE,
        value=refresh_token,
        httponly=True,
        samesite="strict",
        secure=False,
        max_age=7 * 24 * 3600,  # 7 days
        path="/auth/refresh",
    )


# ------------------------------------------------------------------ POST /auth/login

@router.post("/login")
def login(payload: dict, request: Request, response: Response, db: Session = Depends(get_db)):
    username = (payload.get("username") or "").strip()
    password = payload.get("password") or ""

    if not username or not password:
        raise HTTPException(status_code=400, detail="Username and password are required.")

    ip = _client_ip(request)
    ua = request.headers.get("user-agent", "")

    # --- rate limit check
    lock = check_locked(db, username, ip)
    if lock["locked"]:
        write_audit_event(
            db, action="LOGIN_FAILURE", result="failure",
            username=username, ip=ip, user_agent=ua,
            metadata={"reason": lock["reason"], "locked": True},
        )
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=lock["detail"],
            headers={"Retry-After": str(lock["retry_after_seconds"])},
        )

    # --- load user (by username OR email)
    user = (
        db.query(User)
        .filter((User.username == username) | (User.email == username))
        .first()
    )

    if not user or not verify_password(password, user.password_hash):
        record_attempt(db, username, ip, success=False)
        write_audit_event(
            db, action="LOGIN_FAILURE", result="failure",
            username=username, ip=ip, user_agent=ua,
            metadata={"reason": "INVALID_CREDENTIALS"},
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password.",
        )

    if not user.is_active:
        write_audit_event(
            db, action="LOGIN_FAILURE", result="denied",
            user_id=user.id, username=user.username, role=user.role,
            ip=ip, user_agent=ua,
            metadata={"reason": "ACCOUNT_DEACTIVATED"},
        )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is deactivated. Contact your administrator.",
        )

    # --- create session
    session_id = "SES-" + secrets.token_hex(16).upper()
    refresh_token = generate_refresh_token()
    refresh_hash = hash_refresh_token(refresh_token)
    access_token = create_access_token(user.id, user.username, user.role, session_id)

    sess = SessionModel(
        id=session_id,
        user_id=user.id,
        token_hash=refresh_hash,
        ip=ip,
        user_agent=ua,
        created_at=_utcnow_iso(),
        expires_at=refresh_token_expiry_iso(),
    )
    db.add(sess)

    # update user stats
    user.last_login = _utcnow_iso()
    user.login_count = (user.login_count or 0) + 1
    user.failed_login_count = 0   # reset on successful login
    db.commit()

    # record attempt
    record_attempt(db, username, ip, success=True)

    # audit
    write_audit_event(
        db, action="LOGIN_SUCCESS", result="success",
        user_id=user.id, username=user.username, role=user.role,
        session_id=session_id, ip=ip, user_agent=ua,
    )

    _set_cookies(response, access_token, refresh_token)

    return {
        "status": "ok",
        "user": {
            "id":                   user.id,
            "username":             user.username,
            "full_name":            user.full_name,
            "role":                 user.role,
            "must_change_password": user.must_change_password,
        },
        "session_id": session_id,
    }


# ------------------------------------------------------------------ POST /auth/logout

@router.post("/logout")
def logout(
    request: Request,
    response: Response,
    aegis_refresh_token: str = Cookie(None, alias=_REFRESH_COOKIE),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    ip = _client_ip(request)

    # revoke the refresh token session
    if aegis_refresh_token:
        rh = hash_refresh_token(aegis_refresh_token)
        sess = db.query(SessionModel).filter(
            SessionModel.user_id == user.id,
            SessionModel.token_hash == rh,
            SessionModel.revoked == False,
        ).first()
        if sess:
            sess.revoked = True
            sess.revoked_at = _utcnow_iso()
            db.commit()

    write_audit_event(
        db, action="LOGOUT", result="success",
        user_id=user.id, username=user.username, role=user.role,
        ip=ip, user_agent=request.headers.get("user-agent", ""),
    )

    response.delete_cookie(_ACCESS_COOKIE, path="/")
    response.delete_cookie(_REFRESH_COOKIE, path="/auth/refresh")
    return {"status": "logged_out"}


# ------------------------------------------------------------------ GET /auth/me

@router.get("/me")
def me(user: User = Depends(get_current_user)):
    return user.to_dict()


# ------------------------------------------------------------------ POST /auth/refresh

@router.post("/refresh")
def refresh_token(
    request: Request,
    response: Response,
    aegis_refresh_token: str = Cookie(None, alias=_REFRESH_COOKIE),
    db: Session = Depends(get_db),
):
    if not aegis_refresh_token:
        raise HTTPException(status_code=401, detail="No refresh token.")

    rh = hash_refresh_token(aegis_refresh_token)
    now = _utcnow_iso()

    sess = db.query(SessionModel).filter(
        SessionModel.token_hash == rh,
        SessionModel.revoked == False,
        SessionModel.expires_at >= now,
    ).first()

    if not sess:
        raise HTTPException(status_code=401, detail="Session expired or revoked. Please log in again.")

    user = db.query(User).filter(User.id == sess.user_id, User.is_active == True).first()
    if not user:
        raise HTTPException(status_code=401, detail="User not found or deactivated.")

    # Issue new access token (same session_id)
    new_access = create_access_token(user.id, user.username, user.role, sess.id)

    response.set_cookie(
        key=_ACCESS_COOKIE, value=new_access,
        httponly=True, samesite="strict", secure=False, max_age=3600, path="/",
    )

    # Update last activity
    user.last_activity = now
    db.commit()

    return {"status": "refreshed", "role": user.role}


# ------------------------------------------------------------------ POST /auth/change-password

@router.post("/change-password")
def change_password(
    payload: dict,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    old_password = payload.get("old_password") or ""
    new_password = payload.get("new_password") or ""
    ip = _client_ip(request)

    if not old_password or not new_password:
        raise HTTPException(status_code=400, detail="Both old and new passwords are required.")

    if len(new_password) < 6:
        raise HTTPException(status_code=400, detail="New password must be at least 6 characters.")

    if not verify_password(old_password, user.password_hash):
        write_audit_event(
            db, action="PASSWORD_CHANGE_FAILURE", result="failure",
            user_id=user.id, username=user.username, role=user.role, ip=ip,
            metadata={"reason": "WRONG_CURRENT_PASSWORD"},
        )
        raise HTTPException(status_code=400, detail="Current password is incorrect.")

    user.password_hash = hash_password(new_password)
    user.must_change_password = False
    db.commit()

    write_audit_event(
        db, action="PASSWORD_CHANGED", result="success",
        user_id=user.id, username=user.username, role=user.role, ip=ip,
    )

    return {"status": "password_changed"}
