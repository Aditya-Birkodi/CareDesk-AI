"""SQLite storage for doctors and departments."""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any

from src.config import settings
from src.datetime_util import get_tz
from src.store.catalog_seed import DEFAULT_DEPARTMENTS, DEFAULT_DOCTORS

_WEEKDAYS = frozenset(
    {"monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"}
)
_DEFAULT_SLOT_START = "09:00"
_DEFAULT_SLOT_END = "18:00"


def _migrate_doctors_columns(conn: sqlite3.Connection) -> None:
    cols = {row[1] for row in conn.execute("PRAGMA table_info(doctors)").fetchall()}
    if "slot_start" not in cols:
        conn.execute(
            f"ALTER TABLE doctors ADD COLUMN slot_start TEXT NOT NULL DEFAULT '{_DEFAULT_SLOT_START}'"
        )
    if "slot_end" not in cols:
        conn.execute(
            f"ALTER TABLE doctors ADD COLUMN slot_end TEXT NOT NULL DEFAULT '{_DEFAULT_SLOT_END}'"
        )


def _normalize_slot_time(value: str, field: str) -> str:
    raw = value.strip()
    for fmt in ("%H:%M", "%I:%M %p", "%I:%M%p"):
        try:
            parsed = datetime.strptime(raw, fmt)
            return parsed.strftime("%H:%M")
        except ValueError:
            continue
    raise ValueError(f"{field} must be HH:MM (e.g. 09:00).")


def _validate_slot_range(slot_start: str, slot_end: str) -> tuple[str, str]:
    start = _normalize_slot_time(slot_start, "slot_start")
    end = _normalize_slot_time(slot_end, "slot_end")
    if start >= end:
        raise ValueError("End time must be after start time.")
    return start, end


def _db_path() -> Path:
    path = settings.catalog_db_path
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(_db_path())
    conn.row_factory = sqlite3.Row
    return conn


def _now() -> str:
    return datetime.now(get_tz()).isoformat()


def _init_db() -> None:
    with _connect() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS departments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                description TEXT NOT NULL DEFAULT '',
                location TEXT NOT NULL DEFAULT '',
                hours TEXT NOT NULL DEFAULT '',
                phone TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS doctors (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                specialty TEXT NOT NULL,
                department TEXT NOT NULL,
                bio TEXT NOT NULL DEFAULT '',
                symptoms TEXT NOT NULL DEFAULT '[]',
                available_days TEXT NOT NULL DEFAULT '[]',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_doctors_department ON doctors (department)"
        )
        _migrate_doctors_columns(conn)


def _parse_json_list(raw: str | None) -> list[str]:
    if not raw:
        return []
    try:
        data = json.loads(raw)
    except (json.JSONDecodeError, TypeError):
        return []
    if not isinstance(data, list):
        return []
    return [str(item) for item in data]


def _doctor_row_to_dict(row: sqlite3.Row) -> dict[str, Any]:
    keys = row.keys()
    doctor: dict[str, Any] = {
        "id": row["id"],
        "name": row["name"],
        "specialty": row["specialty"],
        "department": row["department"],
        "bio": row["bio"],
        "available_days": _parse_json_list(row["available_days"]),
        "slot_start": row["slot_start"] if "slot_start" in keys else _DEFAULT_SLOT_START,
        "slot_end": row["slot_end"] if "slot_end" in keys else _DEFAULT_SLOT_END,
    }
    symptoms = _parse_json_list(row["symptoms"])
    if symptoms:
        doctor["symptoms"] = symptoms
    return doctor


def _department_row_to_dict(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "name": row["name"],
        "description": row["description"],
        "location": row["location"],
        "hours": row["hours"],
        "phone": row["phone"],
    }


def is_empty() -> bool:
    _init_db()
    with _connect() as conn:
        doctors = conn.execute("SELECT COUNT(*) AS n FROM doctors").fetchone()["n"]
        departments = conn.execute("SELECT COUNT(*) AS n FROM departments").fetchone()["n"]
    return doctors == 0 and departments == 0


def seed_catalog(*, force: bool = False) -> dict[str, Any]:
    """Load default doctors and departments into SQLite when the DB is empty."""
    _init_db()
    if not force and not is_empty():
        return {"doctors": 0, "departments": 0, "skipped": True}

    now = _now()
    dept_count = 0
    doc_count = 0

    with _connect() as conn:
        if force:
            conn.execute("DELETE FROM doctors")
            conn.execute("DELETE FROM departments")

        for dept in DEFAULT_DEPARTMENTS:
            conn.execute(
                """
                INSERT INTO departments (name, description, location, hours, phone, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(name) DO UPDATE SET
                    description = excluded.description,
                    location = excluded.location,
                    hours = excluded.hours,
                    phone = excluded.phone,
                    updated_at = excluded.updated_at
                """,
                (
                    dept["name"].strip(),
                    dept.get("description", "").strip(),
                    dept.get("location", "").strip(),
                    dept.get("hours", "").strip(),
                    dept.get("phone", "").strip(),
                    now,
                    now,
                ),
            )
            dept_count += 1

        for doc in DEFAULT_DOCTORS:
            days = [d.lower() for d in doc.get("available_days", [])]
            symptoms = doc.get("symptoms", [])
            slot_start, slot_end = _validate_slot_range(
                doc.get("slot_start", _DEFAULT_SLOT_START),
                doc.get("slot_end", _DEFAULT_SLOT_END),
            )
            conn.execute(
                """
                INSERT INTO doctors
                (id, name, specialty, department, bio, symptoms, available_days,
                 slot_start, slot_end, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    name = excluded.name,
                    specialty = excluded.specialty,
                    department = excluded.department,
                    bio = excluded.bio,
                    symptoms = excluded.symptoms,
                    available_days = excluded.available_days,
                    slot_start = excluded.slot_start,
                    slot_end = excluded.slot_end,
                    updated_at = excluded.updated_at
                """,
                (
                    doc["id"].strip().lower(),
                    doc["name"].strip(),
                    doc["specialty"].strip(),
                    doc["department"].strip(),
                    doc.get("bio", "").strip(),
                    json.dumps([s.strip() for s in symptoms if s.strip()]),
                    json.dumps(days),
                    slot_start,
                    slot_end,
                    now,
                    now,
                ),
            )
            doc_count += 1

    return {"doctors": doc_count, "departments": dept_count, "skipped": False}


def bootstrap_catalog() -> dict[str, Any]:
    """Initialize DB and seed default catalog data when empty."""
    _init_db()
    return seed_catalog()


def list_doctors_db() -> list[dict[str, Any]]:
    _init_db()
    with _connect() as conn:
        rows = conn.execute("SELECT * FROM doctors ORDER BY name").fetchall()
    return [_doctor_row_to_dict(row) for row in rows]


def list_departments_db() -> list[dict[str, Any]]:
    _init_db()
    with _connect() as conn:
        rows = conn.execute("SELECT * FROM departments ORDER BY name").fetchall()
    return [_department_row_to_dict(row) for row in rows]


def get_doctor_db(doctor_id: str) -> dict[str, Any] | None:
    _init_db()
    needle = doctor_id.strip().lower()
    with _connect() as conn:
        row = conn.execute(
            "SELECT * FROM doctors WHERE lower(id) = ? OR lower(name) = ?",
            (needle, needle),
        ).fetchone()
    return _doctor_row_to_dict(row) if row else None


def get_department_db(name: str) -> dict[str, Any] | None:
    _init_db()
    needle = name.strip().lower()
    with _connect() as conn:
        rows = conn.execute("SELECT * FROM departments").fetchall()
    for row in rows:
        if needle in row["name"].lower():
            return _department_row_to_dict(row)
    return None


def create_doctor_db(data: dict[str, Any]) -> dict[str, Any]:
    _init_db()
    doctor_id = data["id"].strip().lower()
    days = [d.lower() for d in data.get("available_days", [])]
    for day in days:
        if day not in _WEEKDAYS:
            raise ValueError(f"Invalid weekday: {day}")

    symptoms = data.get("symptoms") or []
    slot_start, slot_end = _validate_slot_range(
        data.get("slot_start", _DEFAULT_SLOT_START),
        data.get("slot_end", _DEFAULT_SLOT_END),
    )
    now = _now()
    with _connect() as conn:
        existing = conn.execute(
            "SELECT id FROM doctors WHERE id = ?", (doctor_id,)
        ).fetchone()
        if existing:
            raise ValueError(f"Doctor id already exists: {doctor_id}")

        conn.execute(
            """
            INSERT INTO doctors
            (id, name, specialty, department, bio, symptoms, available_days,
             slot_start, slot_end, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                doctor_id,
                data["name"].strip(),
                data["specialty"].strip(),
                data["department"].strip(),
                data.get("bio", "").strip(),
                json.dumps([s.strip() for s in symptoms if s.strip()]),
                json.dumps(days),
                slot_start,
                slot_end,
                now,
                now,
            ),
        )
    doctor = get_doctor_db(doctor_id)
    if doctor is None:
        raise RuntimeError("Failed to create doctor")
    return doctor


def update_doctor_db(doctor_id: str, data: dict[str, Any]) -> dict[str, Any]:
    _init_db()
    existing = get_doctor_db(doctor_id)
    if existing is None:
        raise ValueError(f"Doctor not found: {doctor_id}")

    doctor = dict(existing)
    for field in ("name", "specialty", "department", "bio"):
        if field in data and data[field] is not None:
            doctor[field] = str(data[field]).strip()

    if "symptoms" in data and data["symptoms"] is not None:
        doctor["symptoms"] = [s.strip() for s in data["symptoms"] if s.strip()]

    if "available_days" in data and data["available_days"] is not None:
        days = [d.lower() for d in data["available_days"]]
        for day in days:
            if day not in _WEEKDAYS:
                raise ValueError(f"Invalid weekday: {day}")
        doctor["available_days"] = days

    if "slot_start" in data or "slot_end" in data:
        slot_start, slot_end = _validate_slot_range(
            data.get("slot_start", doctor.get("slot_start", _DEFAULT_SLOT_START)),
            data.get("slot_end", doctor.get("slot_end", _DEFAULT_SLOT_END)),
        )
        doctor["slot_start"] = slot_start
        doctor["slot_end"] = slot_end

    with _connect() as conn:
        conn.execute(
            """
            UPDATE doctors SET
                name = ?, specialty = ?, department = ?, bio = ?,
                symptoms = ?, available_days = ?, slot_start = ?, slot_end = ?,
                updated_at = ?
            WHERE id = ?
            """,
            (
                doctor["name"],
                doctor["specialty"],
                doctor["department"],
                doctor.get("bio", ""),
                json.dumps(doctor.get("symptoms", [])),
                json.dumps(doctor.get("available_days", [])),
                doctor.get("slot_start", _DEFAULT_SLOT_START),
                doctor.get("slot_end", _DEFAULT_SLOT_END),
                _now(),
                doctor_id.strip().lower(),
            ),
        )
    updated = get_doctor_db(doctor_id)
    if updated is None:
        raise RuntimeError("Failed to update doctor")
    return updated


def delete_doctor_db(doctor_id: str) -> None:
    _init_db()
    with _connect() as conn:
        result = conn.execute(
            "DELETE FROM doctors WHERE lower(id) = ?",
            (doctor_id.strip().lower(),),
        )
    if result.rowcount == 0:
        raise ValueError(f"Doctor not found: {doctor_id}")


def create_department_db(data: dict[str, Any]) -> dict[str, Any]:
    _init_db()
    name = data["name"].strip()
    if get_department_db(name):
        raise ValueError(f"Department already exists: {name}")

    now = _now()
    with _connect() as conn:
        conn.execute(
            """
            INSERT INTO departments (name, description, location, hours, phone, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                name,
                data.get("description", "").strip(),
                data.get("location", "").strip(),
                data.get("hours", "").strip(),
                data.get("phone", "").strip(),
                now,
                now,
            ),
        )
    dept = get_department_db(name)
    if dept is None:
        raise RuntimeError("Failed to create department")
    return dept


def update_department_db(name: str, data: dict[str, Any]) -> dict[str, Any]:
    _init_db()
    existing = get_department_db(name)
    if existing is None:
        raise ValueError(f"Department not found: {name}")

    department = dict(existing)
    new_name = data.get("name", department["name"])
    if new_name and new_name.strip() != department["name"]:
        if get_department_db(new_name.strip()):
            raise ValueError(f"Department already exists: {new_name}")

    for field in ("name", "description", "location", "hours", "phone"):
        if field in data and data[field] is not None:
            department[field] = str(data[field]).strip()

    with _connect() as conn:
        conn.execute(
            """
            UPDATE departments SET
                name = ?, description = ?, location = ?, hours = ?, phone = ?, updated_at = ?
            WHERE name = ?
            """,
            (
                department["name"],
                department["description"],
                department["location"],
                department["hours"],
                department["phone"],
                _now(),
                existing["name"],
            ),
        )
    updated = get_department_db(department["name"])
    if updated is None:
        raise RuntimeError("Failed to update department")
    return updated


def delete_department_db(name: str) -> None:
    _init_db()
    existing = get_department_db(name)
    if existing is None:
        raise ValueError(f"Department not found: {name}")

    with _connect() as conn:
        conn.execute("DELETE FROM departments WHERE name = ?", (existing["name"],))


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Seed catalog SQLite database")
    parser.add_argument("--force", action="store_true", help="Replace existing DB rows")
    args = parser.parse_args()
    result = seed_catalog(force=args.force)
    print(result)
