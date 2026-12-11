"""
AEGIS Auth — Database engine, session factory, and first-run initialisation.

Creates aegis_auth.db (SQLite, WAL mode) beside app.py on first run.
Seeds the default admin account if the users table is empty.
"""
from __future__ import annotations

import hashlib
import os
import secrets
from datetime import datetime, timezone

from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import sessionmaker, Session

from auth.models import Base, User
from auth.security import hash_password

# ------------------------------------------------------------------ path

_HERE = os.path.dirname(os.path.abspath(__file__))
_DB_PATH = os.environ.get(
    "AEGIS_AUTH_DB",
    os.path.join(os.path.dirname(_HERE), "aegis_auth.db"),
)

_CONNECT_ARGS = {"check_same_thread": False}

engine = create_engine(
    f"sqlite:///{_DB_PATH}",
    connect_args=_CONNECT_ARGS,
    pool_pre_ping=True,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


# Enable WAL mode for better concurrent read performance
@event.listens_for(engine, "connect")
def _set_wal(dbapi_connection, _connection_record):
    dbapi_connection.execute("PRAGMA journal_mode=WAL")
    dbapi_connection.execute("PRAGMA foreign_keys=ON")


# ------------------------------------------------------------------ dependency


def get_db():
    """FastAPI dependency — yields a DB session and closes it on exit."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ------------------------------------------------------------------ init


def _gen_user_id() -> str:
    return "USR-" + secrets.token_hex(5).upper()


def _utcnow_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def init_db() -> None:
    """Create all tables and seed the default admin if none exist."""
    Base.metadata.create_all(bind=engine)

    with SessionLocal() as db:
        existing = db.query(User).first()
        if existing:
            return  # already seeded

        admin_username = os.environ.get("AEGIS_DEFAULT_ADMIN_USERNAME", "aegis_admin")
        admin_password = os.environ.get("AEGIS_DEFAULT_ADMIN_PASSWORD", "")

        if not admin_password:
            # Generate a random password and print it once — operator must note it.
            admin_password = secrets.token_urlsafe(16)
            print(
                "\n" + "=" * 60 +
                f"\n  AEGIS FIRST RUN — Default admin created:\n"
                f"  Username : {admin_username}\n"
                f"  Password : {admin_password}\n"
                f"  Change this password immediately after first login.\n" +
                "=" * 60 + "\n"
            )

        admin = User(
            id=_gen_user_id(),
            username=admin_username,
            email="admin@aegis.local",
            full_name="AEGIS Administrator",
            role="admin",
            password_hash=hash_password(admin_password),
            is_active=True,
            must_change_password=True,   # force change on first login
            created_at=_utcnow_iso(),
            created_by="system",
            login_count=0,
            failed_login_count=0,
        )
        db.add(admin)
        db.commit()
