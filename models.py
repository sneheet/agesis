"""
AEGIS Auth — SQLAlchemy ORM Models.

Tables:
  users             — operator accounts
  sessions          — refresh-token ledger (allows revocation)
  login_attempts    — brute-force rate-limit backing store
  audit_log         — append-only investigative audit trail
  blockchain_ledger — Merkle-block commitments over audit events
"""
from __future__ import annotations

import json
from datetime import datetime, timezone

from sqlalchemy import (
    Boolean, Column, Integer, String, Text, DateTime, ForeignKey, Index
)
from sqlalchemy.orm import DeclarativeBase, relationship


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    pass


# ------------------------------------------------------------------ users

class User(Base):
    __tablename__ = "users"

    id                  = Column(String, primary_key=True)        # USR-<10hex>
    username            = Column(String, unique=True, nullable=False)
    email               = Column(String, unique=True)
    full_name           = Column(String, nullable=False)
    role                = Column(String, nullable=False)           # admin|investigator|analyst|viewer
    password_hash       = Column(String, nullable=False)
    is_active           = Column(Boolean, nullable=False, default=True)
    must_change_password= Column(Boolean, nullable=False, default=False)
    totp_secret         = Column(String)                           # nullable — future MFA
    created_at          = Column(String, nullable=False)
    created_by          = Column(String)                           # user_id of creator
    last_login          = Column(String)
    last_activity       = Column(String)
    login_count         = Column(Integer, nullable=False, default=0)
    failed_login_count  = Column(Integer, nullable=False, default=0)

    sessions            = relationship("Session", back_populates="user", cascade="all, delete-orphan")

    def to_dict(self, include_sensitive: bool = False) -> dict:
        d = {
            "id":                   self.id,
            "username":             self.username,
            "email":                self.email,
            "full_name":            self.full_name,
            "role":                 self.role,
            "is_active":            self.is_active,
            "must_change_password": self.must_change_password,
            "created_at":           self.created_at,
            "created_by":           self.created_by,
            "last_login":           self.last_login,
            "last_activity":        self.last_activity,
            "login_count":          self.login_count,
            "failed_login_count":   self.failed_login_count,
        }
        return d


# ------------------------------------------------------------------ sessions

class Session(Base):
    __tablename__ = "sessions"

    id          = Column(String, primary_key=True)       # SES-<uuid>
    user_id     = Column(String, ForeignKey("users.id"), nullable=False)
    token_hash  = Column(String, nullable=False)          # SHA-256 of refresh token
    ip          = Column(String)
    user_agent  = Column(String)
    created_at  = Column(String, nullable=False)
    expires_at  = Column(String, nullable=False)
    revoked     = Column(Boolean, nullable=False, default=False)
    revoked_at  = Column(String)

    user        = relationship("User", back_populates="sessions")

    __table_args__ = (
        Index("ix_sessions_user_id", "user_id"),
        Index("ix_sessions_token_hash", "token_hash"),
    )


# ------------------------------------------------------------------ login_attempts

class LoginAttempt(Base):
    __tablename__ = "login_attempts"

    id           = Column(Integer, primary_key=True, autoincrement=True)
    username     = Column(String)
    ip           = Column(String)
    attempted_at = Column(String, nullable=False)
    success      = Column(Boolean, nullable=False, default=False)

    __table_args__ = (
        Index("ix_login_attempts_username", "username"),
        Index("ix_login_attempts_ip", "ip"),
        Index("ix_login_attempts_attempted_at", "attempted_at"),
    )


# ------------------------------------------------------------------ audit_log

class AuditLog(Base):
    """Append-only audit event log. Never UPDATE or DELETE rows."""
    __tablename__ = "audit_log"

    id                  = Column(Integer, primary_key=True, autoincrement=True)
    event_id            = Column(String, unique=True, nullable=False)   # AUDIT-<10hex>
    timestamp           = Column(String, nullable=False)
    user_id             = Column(String)
    username            = Column(String)
    role                = Column(String)
    session_id          = Column(String)
    action              = Column(String, nullable=False)
    resource_type       = Column(String)
    resource_id         = Column(String)
    corpus              = Column(String)
    case_id             = Column(String)
    result              = Column(String, nullable=False)                 # success|failure|denied
    ip                  = Column(String)
    user_agent          = Column(String)
    metadata_json       = Column(Text)                                   # JSON blob
    previous_event_hash = Column(String, nullable=False)
    event_hash          = Column(String, nullable=False)
    committed_block     = Column(String)                                 # BLK-... once sealed

    __table_args__ = (
        Index("ix_audit_log_user_id",       "user_id"),
        Index("ix_audit_log_action",        "action"),
        Index("ix_audit_log_timestamp",     "timestamp"),
        Index("ix_audit_log_resource_id",   "resource_id"),
        Index("ix_audit_log_corpus",        "corpus"),
        Index("ix_audit_log_committed_block", "committed_block"),
    )

    def to_dict(self) -> dict:
        return {
            "id":                   self.id,
            "event_id":             self.event_id,
            "timestamp":            self.timestamp,
            "user_id":              self.user_id,
            "username":             self.username,
            "role":                 self.role,
            "session_id":           self.session_id,
            "action":               self.action,
            "resource_type":        self.resource_type,
            "resource_id":          self.resource_id,
            "corpus":               self.corpus,
            "case_id":              self.case_id,
            "result":               self.result,
            "ip":                   self.ip,
            "user_agent":           self.user_agent,
            "metadata":             json.loads(self.metadata_json or "{}"),
            "previous_event_hash":  self.previous_event_hash,
            "event_hash":           self.event_hash,
            "committed_block":      self.committed_block,
        }

    def body_for_hash(self) -> dict:
        """All fields that are included in the event_hash computation."""
        return {
            "event_id":             self.event_id,
            "timestamp":            self.timestamp,
            "user_id":              self.user_id,
            "username":             self.username,
            "role":                 self.role,
            "session_id":           self.session_id,
            "action":               self.action,
            "resource_type":        self.resource_type,
            "resource_id":          self.resource_id,
            "corpus":               self.corpus,
            "case_id":              self.case_id,
            "result":               self.result,
            "ip":                   self.ip,
            "metadata":             json.loads(self.metadata_json or "{}"),
            "previous_event_hash":  self.previous_event_hash,
        }


# ------------------------------------------------------------------ blockchain_ledger

class BlockchainLedger(Base):
    """Merkle block commitments over batches of audit events."""
    __tablename__ = "blockchain_ledger"

    id              = Column(Integer, primary_key=True, autoincrement=True)
    block_id        = Column(String, unique=True, nullable=False)     # BLK-000001
    committed_at    = Column(String, nullable=False)
    from_event_id   = Column(String, nullable=False)
    to_event_id     = Column(String, nullable=False)
    event_count     = Column(Integer, nullable=False)
    merkle_root     = Column(String, nullable=False)
    block_hash      = Column(String, nullable=False)
    prev_block_hash = Column(String)
    committed_by    = Column(String, nullable=False, default="system")

    def to_dict(self) -> dict:
        return {
            "id":               self.id,
            "block_id":         self.block_id,
            "committed_at":     self.committed_at,
            "from_event_id":    self.from_event_id,
            "to_event_id":      self.to_event_id,
            "event_count":      self.event_count,
            "merkle_root":      self.merkle_root,
            "block_hash":       self.block_hash,
            "prev_block_hash":  self.prev_block_hash,
            "committed_by":     self.committed_by,
        }
