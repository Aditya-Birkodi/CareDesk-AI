"""Appointment storage and slot management."""

from __future__ import annotations

import sqlite3
import uuid
from datetime import date, datetime, time, timedelta
from pathlib import Path

from src.config import settings
from src.datetime_util import get_tz
from src.store.catalog import doctor_works_on_day, get_doctor

_SLOT_MINUTES = 30
_DEFAULT_SLOT_START = "09:00"
_DEFAULT_SLOT_END = "18:00"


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
            CREATE TABLE IF NOT EXISTS appointments (
                id TEXT PRIMARY KEY,
                doctor_id TEXT NOT NULL,
                patient_name TEXT NOT NULL,
                patient_phone TEXT NOT NULL,
                appointment_at TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'scheduled',
                created_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_appointments_doctor_at "
            "ON appointments (doctor_id, appointment_at)"
        )


def _parse_date(value: str) -> date:
    try:
        return date.fromisoformat(value.strip())
    except ValueError as exc:
        raise ValueError("Date must be YYYY-MM-DD.") from exc


def _parse_datetime(value: str) -> datetime:
    raw = value.strip()
    for fmt in ("%Y-%m-%d %H:%M", "%Y-%m-%dT%H:%M", "%Y-%m-%d %I:%M %p"):
        try:
            parsed = datetime.strptime(raw, fmt)
            return parsed.replace(tzinfo=get_tz())
        except ValueError:
            continue
    raise ValueError("Date/time must be YYYY-MM-DD HH:MM (24-hour).")


def _parse_slot_time(value: str) -> time:
    for fmt in ("%H:%M", "%I:%M %p", "%I:%M%p"):
        try:
            return datetime.strptime(value.strip(), fmt).time()
        except ValueError:
            continue
    raise ValueError(f"Invalid time: {value}")


def _slot_datetimes(doctor: dict, day: date) -> list[datetime]:
    tz = get_tz()
    slot_start = _parse_slot_time(doctor.get("slot_start", _DEFAULT_SLOT_START))
    slot_end = _parse_slot_time(doctor.get("slot_end", _DEFAULT_SLOT_END))
    slots: list[datetime] = []
    cursor = datetime.combine(day, slot_start, tzinfo=tz)
    end = datetime.combine(day, slot_end, tzinfo=tz)
    while cursor < end:
        slots.append(cursor)
        cursor += timedelta(minutes=_SLOT_MINUTES)
    return slots


def _format_slot_time(value: str) -> str:
    return datetime.strptime(value, "%H:%M").strftime("%I:%M %p")


def _booked_slot_details(doctor_id: str, day: date) -> dict[str, dict[str, str]]:
    start = datetime.combine(day, time.min, tzinfo=get_tz()).isoformat()
    end = datetime.combine(day, time.max, tzinfo=get_tz()).isoformat()
    with _connect() as conn:
        rows = conn.execute(
            """
            SELECT id, patient_name, patient_phone, appointment_at
            FROM appointments
            WHERE doctor_id = ? AND status = 'scheduled'
              AND appointment_at >= ? AND appointment_at <= ?
            """,
            (doctor_id, start, end),
        ).fetchall()

    booked: dict[str, dict[str, str]] = {}
    for row in rows:
        when = datetime.fromisoformat(row["appointment_at"]).astimezone(get_tz())
        key = when.strftime("%Y-%m-%d %H:%M")
        booked[key] = {
            "id": row["id"],
            "patient_name": row["patient_name"],
            "patient_phone": row["patient_phone"],
        }
    return booked


def _booked_times(doctor_id: str, day: date) -> set[str]:
    return set(_booked_slot_details(doctor_id, day).keys())


def list_slots_with_status(doctor_id: str, appointment_date: str) -> list[dict[str, str | bool | None]]:
    """Return all 30-minute slots for a doctor on a date with booking status."""
    _init_db()
    doctor = get_doctor(doctor_id)
    if doctor is None:
        raise ValueError(f"Doctor not found: {doctor_id}")

    day = _parse_date(appointment_date)
    weekday = day.strftime("%A").lower()
    if not doctor_works_on_day(doctor, weekday):
        return []

    booked = _booked_slot_details(doctor["id"], day)
    slots: list[dict[str, str | bool | None]] = []
    for slot_dt in _slot_datetimes(doctor, day):
        key = slot_dt.strftime("%Y-%m-%d %H:%M")
        booking = booked.get(key)
        slots.append(
            {
                "datetime": key,
                "time_display": slot_dt.strftime("%I:%M %p"),
                "available": booking is None,
                "appointment_id": booking["id"] if booking else None,
                "patient_name": booking["patient_name"] if booking else None,
                "patient_phone": booking["patient_phone"] if booking else None,
            }
        )
    return slots


def get_slot_schedule(doctor_id: str, appointment_date: str) -> dict[str, str | int | bool | list]:
    """Admin view: doctor metadata plus all slots with booked/available status."""
    doctor = get_doctor(doctor_id)
    if doctor is None:
        raise ValueError(f"Doctor not found: {doctor_id}")

    day = _parse_date(appointment_date)
    weekday = day.strftime("%A").lower()
    works = doctor_works_on_day(doctor, weekday)
    slots = list_slots_with_status(doctor_id, appointment_date) if works else []

    return {
        "doctor_id": doctor["id"],
        "doctor_name": doctor["name"],
        "date": day.isoformat(),
        "weekday": weekday,
        "doctor_available": works,
        "slot_start": doctor.get("slot_start", _DEFAULT_SLOT_START),
        "slot_end": doctor.get("slot_end", _DEFAULT_SLOT_END),
        "slot_start_display": _format_slot_time(doctor.get("slot_start", _DEFAULT_SLOT_START)),
        "slot_end_display": _format_slot_time(doctor.get("slot_end", _DEFAULT_SLOT_END)),
        "slots": slots,
        "total_slots": len(slots),
        "booked_count": sum(1 for slot in slots if not slot["available"]),
        "available_count": sum(1 for slot in slots if slot["available"]),
    }


def get_available_slots(doctor_id: str, appointment_date: str) -> list[str]:
    return [
        slot["datetime"]
        for slot in list_slots_with_status(doctor_id, appointment_date)
        if slot["available"]
    ]


def check_doctor_availability(doctor_id: str, appointment_date: str) -> dict[str, str | int | bool]:
    doctor = get_doctor(doctor_id)
    if doctor is None:
        raise ValueError(f"Doctor not found: {doctor_id}")

    day = _parse_date(appointment_date)
    weekday = day.strftime("%A").lower()
    if not doctor_works_on_day(doctor, weekday):
        return {
            "doctor_id": doctor["id"],
            "doctor_name": doctor["name"],
            "date": day.isoformat(),
            "available": False,
            "open_slots": 0,
            "message": f"{doctor['name']} does not see patients on {weekday.title()}s.",
        }

    slots = get_available_slots(doctor["id"], day.isoformat())
    return {
        "doctor_id": doctor["id"],
        "doctor_name": doctor["name"],
        "date": day.isoformat(),
        "available": bool(slots),
        "open_slots": len(slots),
        "message": (
            f"{doctor['name']} has {len(slots)} open slot(s) on {day.isoformat()}."
            if slots
            else f"{doctor['name']} is fully booked on {day.isoformat()}."
        ),
    }


def book_appointment(
    doctor_id: str,
    appointment_datetime: str,
    patient_name: str,
    patient_phone: str,
) -> dict[str, str]:
    _init_db()
    doctor = get_doctor(doctor_id)
    if doctor is None:
        raise ValueError(f"Doctor not found: {doctor_id}")

    when = _parse_datetime(appointment_datetime)
    if not doctor_works_on_day(doctor, when.strftime("%A").lower()):
        raise ValueError(f"{doctor['name']} is not available on that day.")

    slot_key = when.strftime("%Y-%m-%d %H:%M")
    if slot_key not in get_available_slots(doctor["id"], when.date().isoformat()):
        raise ValueError("That time slot is not available.")

    appointment_id = f"APT-{uuid.uuid4().hex[:8].upper()}"
    now = datetime.now(get_tz()).isoformat()
    with _connect() as conn:
        conn.execute(
            """
            INSERT INTO appointments
            (id, doctor_id, patient_name, patient_phone, appointment_at, status, created_at)
            VALUES (?, ?, ?, ?, ?, 'scheduled', ?)
            """,
            (
                appointment_id,
                doctor["id"],
                patient_name.strip(),
                patient_phone.strip(),
                when.isoformat(),
                now,
            ),
        )
    return {
        "appointment_id": appointment_id,
        "doctor_name": doctor["name"],
        "appointment_at": when.strftime("%A, %B %d, %Y at %I:%M %p %Z"),
        "patient_name": patient_name.strip(),
        "message": (
            f"Booked {patient_name.strip()} with {doctor['name']} on "
            f"{when.strftime('%A, %B %d at %I:%M %p')}. Confirmation: {appointment_id}."
        ),
    }


def _get_appointment(appointment_id: str) -> sqlite3.Row:
    _init_db()
    with _connect() as conn:
        row = conn.execute(
            "SELECT * FROM appointments WHERE id = ?",
            (appointment_id.strip().upper(),),
        ).fetchone()
    if row is None:
        raise ValueError(f"Appointment not found: {appointment_id}")
    if row["status"] != "scheduled":
        raise ValueError(f"Appointment {appointment_id} is already {row['status']}.")
    return row


def reschedule_appointment(appointment_id: str, new_appointment_datetime: str) -> dict[str, str]:
    row = _get_appointment(appointment_id)
    doctor = get_doctor(row["doctor_id"])
    if doctor is None:
        raise ValueError(f"Doctor not found for appointment {appointment_id}")

    when = _parse_datetime(new_appointment_datetime)
    if not doctor_works_on_day(doctor, when.strftime("%A").lower()):
        raise ValueError(f"{doctor['name']} is not available on that day.")

    slot_key = when.strftime("%Y-%m-%d %H:%M")
    open_slots = get_available_slots(doctor["id"], when.date().isoformat())
    if slot_key not in open_slots:
        raise ValueError("That time slot is not available.")

    with _connect() as conn:
        conn.execute(
            "UPDATE appointments SET appointment_at = ? WHERE id = ?",
            (when.isoformat(), row["id"]),
        )
    return {
        "appointment_id": row["id"],
        "doctor_name": doctor["name"],
        "appointment_at": when.strftime("%A, %B %d, %Y at %I:%M %p %Z"),
        "message": (
            f"Rescheduled to {when.strftime('%A, %B %d at %I:%M %p')}. "
            f"Confirmation: {row['id']}."
        ),
    }


def cancel_appointment(appointment_id: str) -> dict[str, str]:
    row = _get_appointment(appointment_id)
    with _connect() as conn:
        conn.execute(
            "UPDATE appointments SET status = 'cancelled' WHERE id = ?",
            (row["id"],),
        )
    when = datetime.fromisoformat(row["appointment_at"]).astimezone(get_tz())
    return {
        "appointment_id": row["id"],
        "appointment_at": when.strftime("%A, %B %d, %Y at %I:%M %p %Z"),
        "message": f"Cancelled appointment {row['id']}.",
    }


def _row_to_dict(row: sqlite3.Row) -> dict[str, str]:
    doctor = get_doctor(row["doctor_id"])
    when = datetime.fromisoformat(row["appointment_at"]).astimezone(get_tz())
    created = datetime.fromisoformat(row["created_at"]).astimezone(get_tz())
    return {
        "id": row["id"],
        "doctor_id": row["doctor_id"],
        "doctor_name": doctor["name"] if doctor else row["doctor_id"],
        "patient_name": row["patient_name"],
        "patient_phone": row["patient_phone"],
        "appointment_at": when.isoformat(),
        "appointment_display": when.strftime("%a, %b %d %Y %I:%M %p"),
        "status": row["status"],
        "created_at": created.isoformat(),
        "created_display": created.strftime("%a, %b %d %Y %I:%M %p"),
    }


def list_appointments(
    status: str | None = None,
    limit: int = 200,
) -> list[dict[str, str]]:
    _init_db()
    query = "SELECT * FROM appointments"
    params: list[str | int] = []
    if status:
        query += " WHERE status = ?"
        params.append(status)
    query += " ORDER BY appointment_at DESC LIMIT ?"
    params.append(limit)
    with _connect() as conn:
        rows = conn.execute(query, params).fetchall()
    return [_row_to_dict(row) for row in rows]


def appointment_stats() -> dict[str, int]:
    _init_db()
    tomorrow_start = datetime.combine(
        datetime.now(get_tz()).date(),
        time.min,
        tzinfo=get_tz(),
    ).isoformat()
    tomorrow_end = datetime.combine(
        datetime.now(get_tz()).date(),
        time.max,
        tzinfo=get_tz(),
    ).isoformat()
    with _connect() as conn:
        scheduled = conn.execute(
            "SELECT COUNT(*) AS n FROM appointments WHERE status = 'scheduled'"
        ).fetchone()["n"]
        cancelled = conn.execute(
            "SELECT COUNT(*) AS n FROM appointments WHERE status = 'cancelled'"
        ).fetchone()["n"]
        today_count = conn.execute(
            """
            SELECT COUNT(*) AS n FROM appointments
            WHERE status = 'scheduled'
              AND appointment_at >= ? AND appointment_at <= ?
            """,
            (tomorrow_start, tomorrow_end),
        ).fetchone()["n"]
        upcoming = conn.execute(
            """
            SELECT COUNT(*) AS n FROM appointments
            WHERE status = 'scheduled' AND appointment_at >= ?
            """,
            (datetime.now(get_tz()).isoformat(),),
        ).fetchone()["n"]
    return {
        "scheduled": scheduled,
        "cancelled": cancelled,
        "today": today_count,
        "upcoming": upcoming,
    }
