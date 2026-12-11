"""
AEGIS Auth — Audit event writer + blockchain integrity layer.

Every security-sensitive HTTP action produces one structured audit event,
written to the audit_log table with a SHA-256 hash chain.

Every AEGIS_AUDIT_BLOCK_SIZE events (default 50), a Merkle block is committed
to blockchain_ledger, sealing the batch with a block hash.

Verification: verify_event() recomputes the hash and checks chain continuity.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import secrets
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from auth.models import AuditLog, BlockchainLedger
from auth.security import canonical_sha256

_BLOCK_SIZE = int(os.environ.get("AEGIS_AUDIT_BLOCK_SIZE", "50"))
_GENESIS_HASH = "0" * 64   # prev_hash of the very first event

# ------------------------------------------------------------------ utilities


def _utcnow_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _new_event_id() -> str:
    return "AUDIT-" + secrets.token_hex(5).upper()


# ------------------------------------------------------------------ Merkle tree


def _merkle_root(hashes: list[str]) -> str:
    """
    Compute a simple binary Merkle root over a list of SHA-256 hex strings.
    If odd number of leaves, duplicate the last one.
    """
    if not hashes:
        return canonical_sha256({"empty": True})
    layer = list(hashes)
    while len(layer) > 1:
        if len(layer) % 2 == 1:
            layer.append(layer[-1])
        next_layer = []
        for i in range(0, len(layer), 2):
            combined = layer[i] + layer[i + 1]
            next_layer.append(
                hashlib.sha256(combined.encode()).hexdigest()
            )
        layer = next_layer
    return layer[0]


# ------------------------------------------------------------------ write audit event


def write_audit_event(
    db: Session,
    *,
    action: str,
    result: str,                        # "success" | "failure" | "denied"
    user_id: str | None    = None,
    username: str | None   = None,
    role: str | None       = None,
    session_id: str | None = None,
    resource_type: str | None = None,
    resource_id: str | None   = None,
    corpus: str | None         = None,
    case_id: str | None        = None,
    ip: str | None             = None,
    user_agent: str | None     = None,
    metadata: dict | None      = None,
) -> AuditLog:
    """
    Write one audit event, hash-chained to the previous event.
    Triggers a block commit when the uncommitted count reaches _BLOCK_SIZE.
    """
    # Get previous event hash for chain continuity
    prev = (
        db.query(AuditLog)
        .order_by(AuditLog.id.desc())
        .first()
    )
    prev_hash = prev.event_hash if prev else _GENESIS_HASH

    event_id = _new_event_id()
    ts = _utcnow_iso()

    # Build the body that is hashed (excludes event_hash itself)
    body = {
        "event_id":             event_id,
        "timestamp":            ts,
        "user_id":              user_id,
        "username":             username,
        "role":                 role,
        "session_id":           session_id,
        "action":               action,
        "resource_type":        resource_type,
        "resource_id":          resource_id,
        "corpus":               corpus,
        "case_id":              case_id,
        "result":               result,
        "ip":                   ip,
        "metadata":             metadata or {},
        "previous_event_hash":  prev_hash,
    }
    event_hash = canonical_sha256(body)

    row = AuditLog(
        event_id             = event_id,
        timestamp            = ts,
        user_id              = user_id,
        username             = username,
        role                 = role,
        session_id           = session_id,
        action               = action,
        resource_type        = resource_type,
        resource_id          = resource_id,
        corpus               = corpus,
        case_id              = case_id,
        result               = result,
        ip                   = ip,
        user_agent           = user_agent,
        metadata_json        = json.dumps(metadata or {}, ensure_ascii=False),
        previous_event_hash  = prev_hash,
        event_hash           = event_hash,
    )
    db.add(row)
    db.commit()
    db.refresh(row)

    # Trigger block commit if threshold reached
    _maybe_commit_block(db)
    return row


# ------------------------------------------------------------------ block commit


def _maybe_commit_block(db: Session) -> None:
    uncommitted = (
        db.query(AuditLog)
        .filter(AuditLog.committed_block == None)
        .count()
    )
    if uncommitted >= _BLOCK_SIZE:
        commit_block(db)


def commit_block(db: Session, committed_by: str = "system") -> BlockchainLedger | None:
    """
    Seal all uncommitted audit events into a Merkle block and save it to blockchain_ledger.
    Returns the new block, or None if there is nothing to commit.
    """
    events = (
        db.query(AuditLog)
        .filter(AuditLog.committed_block == None)
        .order_by(AuditLog.id.asc())
        .all()
    )
    if not events:
        return None

    hashes = [e.event_hash for e in events]
    merkle = _merkle_root(hashes)

    prev_block = (
        db.query(BlockchainLedger)
        .order_by(BlockchainLedger.id.desc())
        .first()
    )
    prev_bh = prev_block.block_hash if prev_block else _GENESIS_HASH
    block_seq = (prev_block.id + 1) if prev_block else 1
    block_id = f"BLK-{block_seq:06d}"
    committed_at = _utcnow_iso()

    block_body = {
        "block_id":         block_id,
        "committed_at":     committed_at,
        "merkle_root":      merkle,
        "prev_block_hash":  prev_bh,
        "from_event_id":    events[0].event_id,
        "to_event_id":      events[-1].event_id,
        "event_count":      len(events),
    }
    block_hash = canonical_sha256(block_body)

    block = BlockchainLedger(
        block_id        = block_id,
        committed_at    = committed_at,
        from_event_id   = events[0].event_id,
        to_event_id     = events[-1].event_id,
        event_count     = len(events),
        merkle_root     = merkle,
        block_hash      = block_hash,
        prev_block_hash = prev_bh,
        committed_by    = committed_by,
    )
    db.add(block)
    db.commit()
    db.refresh(block)

    # Tag all events with this block ID
    for e in events:
        e.committed_block = block_id
    db.commit()

    return block


# ------------------------------------------------------------------ verification


def verify_event(db: Session, event_id: str) -> dict:
    """
    Verify a single audit event's integrity:
    1. Recompute event_hash from stored fields
    2. Check prev_hash matches the actual previous event
    Returns a structured verification result.
    """
    event = db.query(AuditLog).filter(AuditLog.event_id == event_id).first()
    if not event:
        return {"status": "NOT_FOUND", "event_id": event_id}

    # Recompute hash
    body = event.body_for_hash()
    recomputed = canonical_sha256(body)
    hash_match = recomputed == event.event_hash

    # Check chain continuity
    prev = (
        db.query(AuditLog)
        .filter(AuditLog.id < event.id)
        .order_by(AuditLog.id.desc())
        .first()
    )
    if prev is None:
        chain_ok = event.previous_event_hash == _GENESIS_HASH
    else:
        chain_ok = prev.event_hash == event.previous_event_hash

    overall = "VERIFIED" if (hash_match and chain_ok) else "TAMPERED"

    return {
        "status":             overall,
        "event_id":           event_id,
        "hash_match":         hash_match,
        "chain_continuity":   chain_ok,
        "recomputed_hash":    recomputed,
        "stored_hash":        event.event_hash,
        "previous_event_hash": event.previous_event_hash,
        "committed_block":    event.committed_block,
        "timestamp":          event.timestamp,
        "action":             event.action,
    }


def verify_block(db: Session, block_id: str) -> dict:
    """
    Verify a blockchain block:
    1. Recompute block_hash from stored fields
    2. Verify prev_block_hash links correctly
    3. Recompute Merkle root over the events in the block
    """
    block = db.query(BlockchainLedger).filter(BlockchainLedger.block_id == block_id).first()
    if not block:
        return {"status": "NOT_FOUND", "block_id": block_id}

    # Recompute block hash
    body = {
        "block_id":         block.block_id,
        "committed_at":     block.committed_at,
        "merkle_root":      block.merkle_root,
        "prev_block_hash":  block.prev_block_hash,
        "from_event_id":    block.from_event_id,
        "to_event_id":      block.to_event_id,
        "event_count":      block.event_count,
    }
    recomputed_bh = canonical_sha256(body)
    hash_match = recomputed_bh == block.block_hash

    # Recompute Merkle root
    events = (
        db.query(AuditLog)
        .filter(AuditLog.committed_block == block_id)
        .order_by(AuditLog.id.asc())
        .all()
    )
    hashes = [e.event_hash for e in events]
    recomputed_merkle = _merkle_root(hashes)
    merkle_match = recomputed_merkle == block.merkle_root

    # Check prev block link
    if block.prev_block_hash == _GENESIS_HASH:
        chain_ok = True
    else:
        prev_block = (
            db.query(BlockchainLedger)
            .filter(BlockchainLedger.id == block.id - 1)
            .first()
        )
        chain_ok = prev_block is not None and prev_block.block_hash == block.prev_block_hash

    overall = "VERIFIED" if (hash_match and merkle_match and chain_ok) else "TAMPERED"

    return {
        "status":               overall,
        "block_id":             block_id,
        "block_hash_match":     hash_match,
        "merkle_root_match":    merkle_match,
        "chain_continuity":     chain_ok,
        "recomputed_block_hash": recomputed_bh,
        "stored_block_hash":    block.block_hash,
        "recomputed_merkle":    recomputed_merkle,
        "stored_merkle":        block.merkle_root,
        "event_count":          len(events),
        "committed_at":         block.committed_at,
    }
