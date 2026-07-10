"""Admin user storage and authentication."""

from __future__ import annotations

import hashlib
import secrets
import sqlite3
from datetime import datetime
from pathlib import Path

from src.config import settings
from src.datetime_util import get_tz


def _db_path() -> Path:
    path = settings.appointments_db_path.parent / "admin.db"
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(_db_path())
    conn.row_factory = sqlite3.Row
    return conn


def _init_db() -> None:
    with _connect() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS admin_users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT NOT NULL UNIQUE,
                name TEXT NOT NULL,
                password_hash TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )


def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 120_000)
    return f"{salt}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        salt, digest = stored.split("$", 1)
    except ValueError:
        return False
    check = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 120_000)
    return secrets.compare_digest(check.hex(), digest)


def bootstrap_default_admin() -> None:
    """Create default admin from env if no users exist."""
    _init_db()
    with _connect() as conn:
        count = conn.execute("SELECT COUNT(*) AS n FROM admin_users").fetchone()["n"]
        if count:
            return
        now = datetime.now(get_tz()).isoformat()
        conn.execute(
            """
            INSERT INTO admin_users (email, name, password_hash, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                settings.admin_email.lower(),
                settings.admin_name,
                hash_password(settings.admin_password),
                now,
                now,
            ),
        )


def authenticate(email: str, password: str) -> dict | None:
    _init_db()
    with _connect() as conn:
        row = conn.execute(
            "SELECT * FROM admin_users WHERE email = ?",
            (email.lower().strip(),),
        ).fetchone()
    if row is None or not verify_password(password, row["password_hash"]):
        return None
    return _row_to_dict(row)


def get_admin_by_id(admin_id: int) -> dict | None:
    _init_db()
    with _connect() as conn:
        row = conn.execute(
            "SELECT * FROM admin_users WHERE id = ?",
            (admin_id,),
        ).fetchone()
    return _row_to_dict(row) if row else None


def update_admin_profile(
    admin_id: int,
    *,
    name: str | None = None,
    email: str | None = None,
) -> dict:
    _init_db()
    fields: list[str] = []
    params: list[str | int] = []
    if name is not None:
        fields.append("name = ?")
        params.append(name.strip())
    if email is not None:
        fields.append("email = ?")
        params.append(email.lower().strip())
    if not fields:
        admin = get_admin_by_id(admin_id)
        if admin is None:
            raise ValueError("Admin not found")
        return admin

    fields.append("updated_at = ?")
    params.append(datetime.now(get_tz()).isoformat())
    params.append(admin_id)

    with _connect() as conn:
        conn.execute(
            f"UPDATE admin_users SET {', '.join(fields)} WHERE id = ?",
            params,
        )
    admin = get_admin_by_id(admin_id)
    if admin is None:
        raise ValueError("Admin not found")
    return admin


def change_admin_password(admin_id: int, current_password: str, new_password: str) -> None:
    _init_db()
    with _connect() as conn:
        row = conn.execute(
            "SELECT password_hash FROM admin_users WHERE id = ?",
            (admin_id,),
        ).fetchone()
    if row is None:
        raise ValueError("Admin not found")
    if not verify_password(current_password, row["password_hash"]):
        raise ValueError("Current password is incorrect")

    now = datetime.now(get_tz()).isoformat()
    with _connect() as conn:
        conn.execute(
            "UPDATE admin_users SET password_hash = ?, updated_at = ? WHERE id = ?",
            (hash_password(new_password), now, admin_id),
        )


def _row_to_dict(row: sqlite3.Row) -> dict:
    return {
        "id": row["id"],
        "email": row["email"],
        "name": row["name"],
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }
