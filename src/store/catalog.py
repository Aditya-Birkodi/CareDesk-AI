"""Hospital catalog — doctors, departments, and FAQ."""

from __future__ import annotations

import json
import re
import secrets
from functools import lru_cache
from pathlib import Path
from typing import Any

from src.config import settings
from src.store import catalog_db

_WEEKDAYS = (
    "monday",
    "tuesday",
    "wednesday",
    "thursday",
    "friday",
    "saturday",
    "sunday",
)


def _normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text.lower().strip())


def _load_json(path: Path) -> list[dict[str, Any]]:
    with path.open(encoding="utf-8") as f:
        return json.load(f)


@lru_cache(maxsize=1)
def _faq_entries() -> list[dict[str, Any]]:
    return _load_json(settings.hospital_faq_path)


def list_doctors() -> list[dict[str, Any]]:
    return catalog_db.list_doctors_db()


def list_departments() -> list[dict[str, Any]]:
    return catalog_db.list_departments_db()


def list_faq() -> list[dict[str, Any]]:
    return _faq_entries()


def get_doctor(doctor_id: str) -> dict[str, Any] | None:
    return catalog_db.get_doctor_db(doctor_id)


_SYMPTOM_STOPWORDS = frozenset(
    {
        "i",
        "have",
        "had",
        "a",
        "an",
        "the",
        "and",
        "with",
        "my",
        "is",
        "am",
        "are",
        "was",
        "feeling",
        "feel",
        "got",
        "very",
        "some",
        "one",
        "want",
        "visit",
        "see",
        "doctor",
        "appointment",
        "book",
        "tomorrow",
        "today",
        "morning",
        "evening",
        "around",
        "about",
        "clock",
    }
)


def _doctor_haystack(doctor: dict[str, Any]) -> str:
    return _normalize(
        " ".join(
            [
                doctor["id"],
                doctor["name"],
                doctor["specialty"],
                doctor["department"],
                doctor.get("bio", ""),
                " ".join(doctor.get("symptoms", [])),
            ]
        )
    )


def _symptom_tokens(text: str) -> list[str]:
    return [
        token
        for token in re.findall(r"[a-z]+", _normalize(text))
        if len(token) > 2 and token not in _SYMPTOM_STOPWORDS
    ]


def search_doctors(query: str) -> list[dict[str, Any]]:
    needle = _normalize(query)
    if not needle:
        return []

    doctors = list_doctors()
    matches: list[dict[str, Any]] = []
    for doctor in doctors:
        if needle in _doctor_haystack(doctor):
            matches.append(doctor)
    if matches:
        return matches

    tokens = _symptom_tokens(query)
    if not tokens:
        return []

    scored: list[tuple[int, dict[str, Any]]] = []
    for doctor in doctors:
        haystack = _doctor_haystack(doctor)
        score = sum(1 for token in tokens if token in haystack)
        if score:
            scored.append((score, doctor))
    scored.sort(key=lambda item: item[0], reverse=True)
    return [doctor for _, doctor in scored]


def recommend_doctors_for_symptoms(symptoms: str) -> list[dict[str, Any]]:
    """Return doctors ranked by symptom match."""
    return search_doctors(symptoms)


def get_department(name: str) -> dict[str, Any] | None:
    return catalog_db.get_department_db(name)


def search_faq(query: str) -> list[dict[str, Any]]:
    needle = _normalize(query)
    if not needle:
        return []

    scored: list[tuple[int, dict[str, Any]]] = []
    for entry in _faq_entries():
        fields = [
            entry.get("question", ""),
            entry.get("answer", ""),
            " ".join(entry.get("keywords", [])),
        ]
        haystack = _normalize(" ".join(fields))
        score = 0
        for token in needle.split():
            if token in haystack:
                score += 1
        if score:
            scored.append((score, entry))

    scored.sort(key=lambda item: item[0], reverse=True)
    return [entry for _, entry in scored[:3]]


def doctor_works_on_day(doctor: dict[str, Any], weekday: str) -> bool:
    return weekday.lower() in [day.lower() for day in doctor.get("available_days", [])]


def format_doctor_summary(doctor: dict[str, Any]) -> str:
    days = ", ".join(day.title() for day in doctor.get("available_days", []))
    start = doctor.get("slot_start", "09:00")
    end = doctor.get("slot_end", "18:00")
    return (
        f"{doctor['name']} ({doctor['id']}) — {doctor['specialty']}, "
        f"{doctor['department']}. Available: {days}. Hours: {start}–{end}."
    )


def format_department_summary(department: dict[str, Any]) -> str:
    return (
        f"{department['name']}: {department['description']} "
        f"Location: {department['location']}. Hours: {department['hours']}. "
        f"Phone: {department['phone']}."
    )


def _slugify_id(name: str, prefix: str = "dr") -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return f"{prefix}-{slug}" if slug else f"{prefix}-{secrets.token_hex(4)}"


def bootstrap_catalog() -> dict[str, Any]:
    return catalog_db.bootstrap_catalog()


def create_doctor(data: dict[str, Any]) -> dict[str, Any]:
    doctor_id = (data.get("id") or _slugify_id(data["name"])).strip().lower()
    payload = {**data, "id": doctor_id}
    return catalog_db.create_doctor_db(payload)


def update_doctor(doctor_id: str, data: dict[str, Any]) -> dict[str, Any]:
    return catalog_db.update_doctor_db(doctor_id, data)


def delete_doctor(doctor_id: str) -> None:
    catalog_db.delete_doctor_db(doctor_id)


def update_doctor_availability(
    doctor_id: str,
    available_days: list[str],
    *,
    slot_start: str | None = None,
    slot_end: str | None = None,
) -> dict[str, Any]:
    payload: dict[str, Any] = {"available_days": available_days}
    if slot_start is not None:
        payload["slot_start"] = slot_start
    if slot_end is not None:
        payload["slot_end"] = slot_end
    return update_doctor(doctor_id, payload)


def create_department(data: dict[str, Any]) -> dict[str, Any]:
    return catalog_db.create_department_db(data)


def update_department(name: str, data: dict[str, Any]) -> dict[str, Any]:
    return catalog_db.update_department_db(name, data)


def delete_department(name: str) -> None:
    catalog_db.delete_department_db(name)
