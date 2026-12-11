"""
AEGIS Auth — Login rate limiter.

Uses the login_attempts table (DB-backed) to enforce:
  - 5 failures per username in 5 minutes → 15-minute account lockout
  - 10 failures per IP in 5 minutes → IP-level lockout
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from auth.models import LoginAttempt

_WINDOW_MINUTES       = 5
_MAX_PER_USERNAME     = 5
_MAX_PER_IP           = 10
_LOCKOUT_MINUTES      = 15


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _cutoff(minutes: int) -> str:
    return (_utcnow() - timedelta(minutes=minutes)).isoformat(timespec="seconds")


def record_attempt(db: Session, username: str, ip: str, success: bool) -> None:
    """Write a login attempt row. Always call this after every login attempt."""
    db.add(LoginAttempt(
        username=username,
        ip=ip,
        attempted_at=_utcnow().isoformat(timespec="seconds"),
        success=success,
    ))
    db.commit()


def check_locked(db: Session, username: str, ip: str) -> dict:
    """
    Returns {"locked": bool, "reason": str, "retry_after_seconds": int}.
    Call BEFORE attempting authentication.
    """
    window_cutoff = _cutoff(_WINDOW_MINUTES)

    # --- username-level lock
    user_failures = (
        db.query(LoginAttempt)
        .filter(
            LoginAttempt.username == username,
            LoginAttempt.success == False,
            LoginAttempt.attempted_at >= window_cutoff,
        )
        .count()
    )
    if user_failures >= _MAX_PER_USERNAME:
        # Find the most recent failure to compute retry-after
        last = (
            db.query(LoginAttempt)
            .filter(LoginAttempt.username == username, LoginAttempt.success == False)
            .order_by(LoginAttempt.attempted_at.desc())
            .first()
        )
        if last:
            last_dt = datetime.fromisoformat(last.attempted_at).replace(tzinfo=timezone.utc)
            unlock_dt = last_dt + timedelta(minutes=_LOCKOUT_MINUTES)
            remaining = max(0, int((unlock_dt - _utcnow()).total_seconds()))
        else:
            remaining = _LOCKOUT_MINUTES * 60
        return {
            "locked": True,
            "reason": "TOO_MANY_FAILURES",
            "detail": f"Account temporarily locked after {_MAX_PER_USERNAME} failed attempts. "
                      f"Try again in {remaining // 60}m {remaining % 60}s.",
            "retry_after_seconds": remaining,
        }

    # --- IP-level lock
    ip_failures = (
        db.query(LoginAttempt)
        .filter(
            LoginAttempt.ip == ip,
            LoginAttempt.success == False,
            LoginAttempt.attempted_at >= window_cutoff,
        )
        .count()
    )
    if ip_failures >= _MAX_PER_IP:
        return {
            "locked": True,
            "reason": "IP_RATE_LIMITED",
            "detail": f"Too many failed attempts from this network. Try again later.",
            "retry_after_seconds": _LOCKOUT_MINUTES * 60,
        }

    return {"locked": False, "reason": None, "detail": None, "retry_after_seconds": 0}


def cleanup_old_attempts(db: Session, older_than_hours: int = 24) -> int:
    """Prune stale attempt rows to keep the table small."""
    cutoff = (_utcnow() - timedelta(hours=older_than_hours)).isoformat(timespec="seconds")
    deleted = db.query(LoginAttempt).filter(LoginAttempt.attempted_at < cutoff).delete()
    db.commit()
    return deleted
