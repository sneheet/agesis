"""
AEGIS Auth — Admin API routes (admin role only).

Endpoints:
  GET    /admin/users                    — list all users
  POST   /admin/users                    — create a new user
  GET    /admin/users/{user_id}          — get user detail
  PATCH  /admin/users/{user_id}          — update role / status
  DELETE /admin/users/{user_id}/deactivate — deactivate user

  GET    /admin/audit                    — paginated audit log (with filters)
  GET    /admin/audit/{event_id}         — single audit event detail
  POST   /admin/audit/verify/{event_id}  — verify event integrity
  POST   /admin/audit/commit-block       — manually force a block commit

  GET    /admin/blockchain               — list blockchain ledger blocks
  GET    /admin/blockchain/{block_id}    — block detail
  POST   /admin/blockchain/verify/{block_id} — verify block integrity

  GET    /admin/security-signals         — aggregated security anomaly signals
  GET    /admin/sessions                 — active sessions
  DELETE /admin/sessions/{session_id}    — revoke session

  GET    /admin/health                   — system health stats
"""
from __future__ import annotations

import secrets
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.orm import Session
from sqlalchemy import func, text

from auth.audit import commit_block, verify_event, verify_block, write_audit_event
from auth.database import get_db
from auth.dependencies import require_admin
from auth.models import AuditLog, BlockchainLedger, LoginAttempt, Session as SessionModel, User
from auth.rbac import ALL_ROLES
from auth.security import hash_password

router = APIRouter(prefix="/admin", tags=["admin"])


def _utcnow_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _gen_user_id() -> str:
    return "USR-" + secrets.token_hex(5).upper()


# ================================================================== USERS

@router.get("/users")
def list_users(
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    users = db.query(User).order_by(User.created_at.desc()).all()
    return {"users": [u.to_dict() for u in users], "total": len(users)}


@router.get("/users/{user_id}")
def get_user(
    user_id: str,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    u = db.query(User).filter(User.id == user_id).first()
    if not u:
        raise HTTPException(404, "User not found.")
    return u.to_dict()


@router.post("/users", status_code=status.HTTP_201_CREATED)
def create_user(
    payload: dict,
    request: Request,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    username  = (payload.get("username") or "").strip()
    full_name = (payload.get("full_name") or "").strip()
    role      = (payload.get("role") or "viewer").strip()
    email     = (payload.get("email") or "").strip() or None
    password  = payload.get("password") or ""

    if not username or not full_name or not password:
        raise HTTPException(400, "username, full_name, and password are required.")
    if role not in ALL_ROLES:
        raise HTTPException(400, f"role must be one of: {ALL_ROLES}")
    if len(password) < 6:
        raise HTTPException(400, "Password must be at least 6 characters.")

    existing = db.query(User).filter(
        (User.username == username) | (User.email == email)
    ).first()
    if existing:
        raise HTTPException(409, "Username or email already exists.")

    user = User(
        id=_gen_user_id(),
        username=username,
        email=email,
        full_name=full_name,
        role=role,
        password_hash=hash_password(password),
        is_active=True,
        must_change_password=True,
        created_at=_utcnow_iso(),
        created_by=admin.id,
        login_count=0,
        failed_login_count=0,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    write_audit_event(
        db, action="ADMIN_CREATE_USER", result="success",
        user_id=admin.id, username=admin.username, role=admin.role,
        resource_type="user", resource_id=user.id,
        ip=request.client.host if request.client else None,
        metadata={"new_user": username, "new_role": role},
    )

    return user.to_dict()


@router.patch("/users/{user_id}")
def update_user(
    user_id: str,
    payload: dict,
    request: Request,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    u = db.query(User).filter(User.id == user_id).first()
    if not u:
        raise HTTPException(404, "User not found.")

    changes = {}

    if "role" in payload:
        new_role = payload["role"]
        if new_role not in ALL_ROLES:
            raise HTTPException(400, f"role must be one of: {ALL_ROLES}")
        changes["role"] = f"{u.role} → {new_role}"
        u.role = new_role

    if "full_name" in payload:
        u.full_name = payload["full_name"]
        changes["full_name"] = "updated"

    if "email" in payload:
        u.email = payload["email"]
        changes["email"] = "updated"

    if "is_active" in payload:
        u.is_active = bool(payload["is_active"])
        changes["is_active"] = u.is_active

    db.commit()

    action = "ADMIN_DEACTIVATE_USER" if "is_active" in payload and not u.is_active else "ADMIN_UPDATE_USER"
    write_audit_event(
        db, action=action, result="success",
        user_id=admin.id, username=admin.username, role=admin.role,
        resource_type="user", resource_id=user_id,
        ip=request.client.host if request.client else None,
        metadata={"changes": changes, "target_user": u.username},
    )

    return u.to_dict()


@router.delete("/users/{user_id}/deactivate")
def deactivate_user(
    user_id: str,
    request: Request,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    if user_id == admin.id:
        raise HTTPException(400, "Cannot deactivate your own account.")
    u = db.query(User).filter(User.id == user_id).first()
    if not u:
        raise HTTPException(404, "User not found.")
    u.is_active = False
    db.commit()

    write_audit_event(
        db, action="ADMIN_DEACTIVATE_USER", result="success",
        user_id=admin.id, username=admin.username, role=admin.role,
        resource_type="user", resource_id=user_id,
        ip=request.client.host if request.client else None,
        metadata={"target_user": u.username},
    )
    return {"status": "deactivated", "user_id": user_id}


# ================================================================== AUDIT LOG

@router.get("/audit")
def list_audit(
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
    # filters
    user_id:       str  = Query(None),
    username:      str  = Query(None),
    role:          str  = Query(None),
    action:        str  = Query(None),
    result:        str  = Query(None),
    corpus:        str  = Query(None),
    resource_id:   str  = Query(None),
    session_id:    str  = Query(None),
    date_from:     str  = Query(None),
    date_to:       str  = Query(None),
    # pagination
    limit:  int = Query(50, le=200),
    offset: int = Query(0),
):
    q = db.query(AuditLog)
    if user_id:       q = q.filter(AuditLog.user_id == user_id)
    if username:      q = q.filter(AuditLog.username.ilike(f"%{username}%"))
    if role:          q = q.filter(AuditLog.role == role)
    if action:        q = q.filter(AuditLog.action.ilike(f"%{action}%"))
    if result:        q = q.filter(AuditLog.result == result)
    if corpus:        q = q.filter(AuditLog.corpus == corpus)
    if resource_id:   q = q.filter(AuditLog.resource_id.ilike(f"%{resource_id}%"))
    if session_id:    q = q.filter(AuditLog.session_id == session_id)
    if date_from:     q = q.filter(AuditLog.timestamp >= date_from)
    if date_to:       q = q.filter(AuditLog.timestamp <= date_to)

    total = q.count()
    events = q.order_by(AuditLog.id.desc()).offset(offset).limit(limit).all()

    write_audit_event(
        db, action="ADMIN_VIEW_LOGS", result="success",
        user_id=admin.id, username=admin.username, role=admin.role,
        metadata={"filters": {"user_id": user_id, "action": action, "corpus": corpus}},
    )

    return {
        "total": total,
        "offset": offset,
        "limit": limit,
        "events": [e.to_dict() for e in events],
    }


@router.get("/audit/{event_id}")
def get_audit_event(
    event_id: str,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    ev = db.query(AuditLog).filter(AuditLog.event_id == event_id).first()
    if not ev:
        raise HTTPException(404, "Audit event not found.")
    return ev.to_dict()


@router.post("/audit/verify/{event_id}")
def verify_audit_event(
    event_id: str,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    result = verify_event(db, event_id)
    write_audit_event(
        db, action="INTEGRITY_VERIFY", result="success",
        user_id=admin.id, username=admin.username, role=admin.role,
        resource_type="audit_event", resource_id=event_id,
        metadata={"verification_result": result.get("status")},
    )
    return result


@router.post("/audit/commit-block")
def force_commit_block(
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    block = commit_block(db, committed_by=admin.id)
    if not block:
        return {"status": "nothing_to_commit", "message": "No uncommitted audit events found."}
    write_audit_event(
        db, action="ADMIN_COMMIT_BLOCK", result="success",
        user_id=admin.id, username=admin.username, role=admin.role,
        resource_type="blockchain_block", resource_id=block.block_id,
        metadata={"event_count": block.event_count},
    )
    return {"status": "committed", "block": block.to_dict()}


# ================================================================== BLOCKCHAIN

@router.get("/blockchain")
def list_blockchain(
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
    limit: int = Query(20, le=100),
    offset: int = Query(0),
):
    total = db.query(BlockchainLedger).count()
    blocks = (
        db.query(BlockchainLedger)
        .order_by(BlockchainLedger.id.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )
    uncommitted = db.query(AuditLog).filter(AuditLog.committed_block == None).count()

    return {
        "total_blocks": total,
        "uncommitted_events": uncommitted,
        "offset": offset,
        "limit": limit,
        "blocks": [b.to_dict() for b in blocks],
    }


@router.get("/blockchain/{block_id}")
def get_block(
    block_id: str,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    block = db.query(BlockchainLedger).filter(BlockchainLedger.block_id == block_id).first()
    if not block:
        raise HTTPException(404, "Block not found.")
    events = (
        db.query(AuditLog)
        .filter(AuditLog.committed_block == block_id)
        .order_by(AuditLog.id.asc())
        .all()
    )
    return {
        "block": block.to_dict(),
        "events": [e.to_dict() for e in events],
    }


@router.post("/blockchain/verify/{block_id}")
def verify_blockchain_block(
    block_id: str,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    result = verify_block(db, block_id)
    write_audit_event(
        db, action="INTEGRITY_VERIFY", result="success",
        user_id=admin.id, username=admin.username, role=admin.role,
        resource_type="blockchain_block", resource_id=block_id,
        metadata={"verification_result": result.get("status")},
    )
    return result


# ================================================================== SECURITY SIGNALS

@router.get("/security-signals")
def security_signals(
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
    hours: int = Query(24, le=168),
):
    """
    Aggregate security-relevant patterns from the audit log.
    Returns neutral signals — never labels activity as "malicious".
    """
    from datetime import timedelta
    cutoff = (datetime.now(timezone.utc) - timedelta(hours=hours)).isoformat(timespec="seconds")

    # Repeated login failures per username
    login_failures = (
        db.query(AuditLog.username, func.count(AuditLog.id).label("count"))
        .filter(
            AuditLog.action == "LOGIN_FAILURE",
            AuditLog.timestamp >= cutoff,
            AuditLog.username != None,
        )
        .group_by(AuditLog.username)
        .having(func.count(AuditLog.id) >= 3)
        .order_by(func.count(AuditLog.id).desc())
        .all()
    )

    # Denied access (role violations)
    access_denied = (
        db.query(AuditLog.username, AuditLog.action, func.count(AuditLog.id).label("count"))
        .filter(
            AuditLog.result == "denied",
            AuditLog.timestamp >= cutoff,
        )
        .group_by(AuditLog.username, AuditLog.action)
        .order_by(func.count(AuditLog.id).desc())
        .limit(20)
        .all()
    )

    # Role changes
    role_changes = (
        db.query(AuditLog)
        .filter(
            AuditLog.action.in_(["ADMIN_UPDATE_USER", "ADMIN_DEACTIVATE_USER"]),
            AuditLog.timestamp >= cutoff,
        )
        .order_by(AuditLog.timestamp.desc())
        .limit(20)
        .all()
    )

    # High-volume evidence access
    evidence_access = (
        db.query(AuditLog.username, func.count(AuditLog.id).label("count"))
        .filter(
            AuditLog.action.in_(["VIEW_EVIDENCE", "VIEW_EVIDENCE_DOCS"]),
            AuditLog.timestamp >= cutoff,
        )
        .group_by(AuditLog.username)
        .order_by(func.count(AuditLog.id).desc())
        .limit(10)
        .all()
    )

    # Blockchain integrity mismatches (if any were recorded)
    integrity_mismatches = (
        db.query(AuditLog)
        .filter(
            AuditLog.action == "INTEGRITY_VERIFY",
            AuditLog.timestamp >= cutoff,
        )
        .order_by(AuditLog.timestamp.desc())
        .limit(10)
        .all()
    )

    # Uncommitted events count
    uncommitted = db.query(AuditLog).filter(AuditLog.committed_block == None).count()

    write_audit_event(
        db, action="ADMIN_SIGNALS", result="success",
        user_id=admin.id, username=admin.username, role=admin.role,
    )

    return {
        "window_hours": hours,
        "signals": {
            "repeated_login_failures": [
                {"username": r.username, "failure_count": r.count}
                for r in login_failures
            ],
            "access_denied_events": [
                {"username": r.username, "action": r.action, "count": r.count}
                for r in access_denied
            ],
            "role_changes": [e.to_dict() for e in role_changes],
            "high_volume_evidence_access": [
                {"username": r.username, "access_count": r.count}
                for r in evidence_access
            ],
            "integrity_verifications": [e.to_dict() for e in integrity_mismatches],
            "uncommitted_audit_events": uncommitted,
        },
    }


# ================================================================== SESSIONS

@router.get("/sessions")
def list_sessions(
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
    active_only: bool = Query(True),
):
    now = _utcnow_iso()
    q = db.query(SessionModel)
    if active_only:
        q = q.filter(SessionModel.revoked == False, SessionModel.expires_at >= now)
    sessions = q.order_by(SessionModel.created_at.desc()).limit(100).all()
    return {
        "sessions": [
            {
                "id": s.id, "user_id": s.user_id,
                "ip": s.ip, "created_at": s.created_at,
                "expires_at": s.expires_at, "revoked": s.revoked,
            }
            for s in sessions
        ]
    }


@router.delete("/sessions/{session_id}")
def revoke_session(
    session_id: str,
    request: Request,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    sess = db.query(SessionModel).filter(SessionModel.id == session_id).first()
    if not sess:
        raise HTTPException(404, "Session not found.")
    sess.revoked = True
    sess.revoked_at = _utcnow_iso()
    db.commit()

    write_audit_event(
        db, action="ADMIN_REVOKE_SESSION", result="success",
        user_id=admin.id, username=admin.username, role=admin.role,
        resource_type="session", resource_id=session_id,
        ip=request.client.host if request.client else None,
        metadata={"target_user": sess.user_id},
    )
    return {"status": "revoked", "session_id": session_id}


# ================================================================== HEALTH

@router.get("/health")
def admin_health(
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    user_count    = db.query(User).count()
    active_users  = db.query(User).filter(User.is_active == True).count()
    total_events  = db.query(AuditLog).count()
    total_blocks  = db.query(BlockchainLedger).count()
    uncommitted   = db.query(AuditLog).filter(AuditLog.committed_block == None).count()
    active_sess   = db.query(SessionModel).filter(
        SessionModel.revoked == False,
        SessionModel.expires_at >= _utcnow_iso(),
    ).count()

    last_block = db.query(BlockchainLedger).order_by(BlockchainLedger.id.desc()).first()

    return {
        "users":              {"total": user_count, "active": active_users},
        "audit_events":       {"total": total_events, "uncommitted": uncommitted},
        "blockchain":         {
            "total_blocks": total_blocks,
            "last_block": last_block.block_id if last_block else None,
            "last_committed_at": last_block.committed_at if last_block else None,
        },
        "active_sessions": active_sess,
    }
