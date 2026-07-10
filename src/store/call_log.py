"""Call session and turn logging for admin tracking."""

from __future__ import annotations

import sqlite3
from datetime import datetime
from pathlib import Path
from src.config import settings
from src.datetime_util import get_tz


def _db_path() -> Path:
    path = settings.appointments_db_path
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
            CREATE TABLE IF NOT EXISTS call_sessions (
                id TEXT PRIMARY KEY,
                started_at TEXT NOT NULL,
                ended_at TEXT
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS call_turns (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT NOT NULL,
                user_text TEXT NOT NULL,
                agent_text TEXT,
                stt_seconds REAL,
                llm_seconds REAL,
                tts_seconds REAL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (session_id) REFERENCES call_sessions (id)
            )
            """
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_call_turns_session "
            "ON call_turns (session_id, created_at)"
        )


def start_session(session_id: str) -> None:
    _init_db()
    now = datetime.now(get_tz()).isoformat()
    with _connect() as conn:
        conn.execute(
            "INSERT OR IGNORE INTO call_sessions (id, started_at) VALUES (?, ?)",
            (session_id, now),
        )


def end_session(session_id: str) -> None:
    _init_db()
    now = datetime.now(get_tz()).isoformat()
    with _connect() as conn:
        conn.execute(
            "UPDATE call_sessions SET ended_at = ? WHERE id = ?",
            (now, session_id),
        )


def log_turn(
    session_id: str,
    user_text: str,
    agent_text: str | None = None,
    *,
    stt_seconds: float | None = None,
    llm_seconds: float | None = None,
    tts_seconds: float | None = None,
) -> None:
    _init_db()
    now = datetime.now(get_tz()).isoformat()
    with _connect() as conn:
        conn.execute(
            """
            INSERT INTO call_turns
            (session_id, user_text, agent_text, stt_seconds, llm_seconds, tts_seconds, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                session_id,
                user_text,
                agent_text,
                stt_seconds,
                llm_seconds,
                tts_seconds,
                now,
            ),
        )


def _format_dt(iso: str | None) -> str | None:
    if not iso:
        return None
    return datetime.fromisoformat(iso).astimezone(get_tz()).strftime("%a, %b %d %I:%M %p")


def list_sessions(limit: int = 50) -> list[dict]:
    _init_db()
    with _connect() as conn:
        rows = conn.execute(
            """
            SELECT
                s.id,
                s.started_at,
                s.ended_at,
                COUNT(t.id) AS turn_count
            FROM call_sessions s
            LEFT JOIN call_turns t ON t.session_id = s.id
            GROUP BY s.id
            ORDER BY s.started_at DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
    return [
        {
            "id": row["id"],
            "short_id": row["id"][:8],
            "started_at": row["started_at"],
            "ended_at": row["ended_at"],
            "started_display": _format_dt(row["started_at"]),
            "ended_display": _format_dt(row["ended_at"]),
            "turn_count": row["turn_count"],
            "active": row["ended_at"] is None,
        }
        for row in rows
    ]


def list_turns(session_id: str | None = None, limit: int = 100) -> list[dict]:
    _init_db()
    if session_id:
        query = """
            SELECT * FROM call_turns
            WHERE session_id = ?
            ORDER BY created_at ASC
        """
        params: list[str | int] = [session_id]
    else:
        query = """
            SELECT * FROM call_turns
            ORDER BY created_at DESC
            LIMIT ?
        """
        params = [limit]
    with _connect() as conn:
        rows = conn.execute(query, params).fetchall()
    results = []
    for row in rows:
        created = datetime.fromisoformat(row["created_at"]).astimezone(get_tz())
        results.append(
            {
                "id": row["id"],
                "session_id": row["session_id"],
                "session_short": row["session_id"][:8],
                "user_text": row["user_text"],
                "agent_text": row["agent_text"],
                "stt_seconds": row["stt_seconds"],
                "llm_seconds": row["llm_seconds"],
                "tts_seconds": row["tts_seconds"],
                "created_at": row["created_at"],
                "created_display": created.strftime("%a, %b %d %I:%M %p"),
            }
        )
    if not session_id:
        results.reverse()
    return results


def call_stats() -> dict[str, int]:
    _init_db()
    with _connect() as conn:
        total_sessions = conn.execute(
            "SELECT COUNT(*) AS n FROM call_sessions"
        ).fetchone()["n"]
        active_sessions = conn.execute(
            "SELECT COUNT(*) AS n FROM call_sessions WHERE ended_at IS NULL"
        ).fetchone()["n"]
        total_turns = conn.execute(
            "SELECT COUNT(*) AS n FROM call_turns"
        ).fetchone()["n"]
    return {
        "total_sessions": total_sessions,
        "active_sessions": active_sessions,
        "total_turns": total_turns,
    }
