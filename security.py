"""
AEGIS Auth — Security utilities.

Provides:
  - bcrypt password hashing / verification (direct bcrypt library)
  - JWT access token creation and verification
  - Refresh token generation
  - Canonical SHA-256 (matches engine.py convention)
"""
from __future__ import annotations

import hashlib
import json
import os
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any

import bcrypt as _bcrypt
from jose import JWTError, jwt

# Load .env if not already loaded
_HERE = os.path.dirname(os.path.abspath(__file__))
_ENV_PATH = os.path.join(os.path.dirname(_HERE), ".env")
if os.path.exists(_ENV_PATH):
    with open(_ENV_PATH, encoding="utf-8") as _f:
        for _line in _f:
            _line = _line.strip()
            if _line and not _line.startswith("#") and "=" in _line:
                _k, _v = _line.split("=", 1)
                os.environ.setdefault(_k.strip(), _v.strip())

_JWT_SECRET = os.environ.get("AEGIS_JWT_SECRET", "")
if not _JWT_SECRET:
    import warnings
    warnings.warn(
        "AEGIS_JWT_SECRET is not set in .env — using a random ephemeral secret. "
        "All sessions will be invalidated on restart.",
        stacklevel=1,
    )
    _JWT_SECRET = secrets.token_hex(32)

_JWT_ALGORITHM    = "HS256"
_ACCESS_EXPIRY    = int(os.environ.get("AEGIS_JWT_EXPIRY_MINUTES", "60"))
_REFRESH_EXPIRY   = int(os.environ.get("AEGIS_REFRESH_EXPIRY_DAYS", "7"))

# ------------------------------------------------------------------ password
# Use bcrypt directly to avoid passlib 1.7.4 / bcrypt 5.x incompatibility


def hash_password(plain: str) -> str:
    """Return bcrypt hash of the plaintext password (bcrypt library directly)."""
    # bcrypt.hashpw requires bytes; password capped at 72 bytes (bcrypt limit)
    password_bytes = plain.encode("utf-8")[:72]
    return _bcrypt.hashpw(password_bytes, _bcrypt.gensalt(rounds=12)).decode("utf-8")


def verify_password(plain: str, hashed: str) -> bool:
    """Return True if plain matches the bcrypt hash."""
    try:
        return _bcrypt.checkpw(plain.encode("utf-8")[:72], hashed.encode("utf-8"))
    except Exception:
        return False


# ------------------------------------------------------------------ JWT

def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def create_access_token(user_id: str, username: str, role: str, session_id: str) -> str:
    """Create a signed JWT access token (short-lived)."""
    expire = _utcnow() + timedelta(minutes=_ACCESS_EXPIRY)
    payload = {
        "sub":        user_id,
        "username":   username,
        "role":       role,
        "session_id": session_id,
        "exp":        expire,
        "iat":        _utcnow(),
        "type":       "access",
    }
    return jwt.encode(payload, _JWT_SECRET, algorithm=_JWT_ALGORITHM)


def decode_access_token(token: str) -> dict:
    """
    Decode and verify a JWT access token.
    Raises JWTError on any failure (expired, bad sig, wrong type).
    """
    payload = jwt.decode(token, _JWT_SECRET, algorithms=[_JWT_ALGORITHM])
    if payload.get("type") != "access":
        raise JWTError("Not an access token")
    return payload


# ------------------------------------------------------------------ refresh token

def generate_refresh_token() -> str:
    """Return a cryptographically random 64-byte URL-safe token."""
    return secrets.token_urlsafe(64)


def hash_refresh_token(token: str) -> str:
    """SHA-256 hash of the refresh token — what we store in the DB."""
    return hashlib.sha256(token.encode()).hexdigest()


def refresh_token_expiry_iso() -> str:
    exp = _utcnow() + timedelta(days=_REFRESH_EXPIRY)
    return exp.isoformat(timespec="seconds")


# ------------------------------------------------------------------ canonical hash (shared with engine.py pattern)

def canonical_sha256(data: dict) -> str:
    """
    Deterministic SHA-256 over sorted-key JSON.
    Matches engine.py's canonical_hash() convention.
    """
    blob = json.dumps(data, ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()
