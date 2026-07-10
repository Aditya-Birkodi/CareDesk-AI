"""LiveKit function tools for the hospital receptionist."""

from __future__ import annotations

from datetime import datetime

from livekit.agents import function_tool

from src.datetime_util import format_ist_tool_response
from src.store import (
    book_appointment as _book_appointment,
    cancel_appointment as _cancel_appointment,
    check_doctor_availability as _check_doctor_availability,
    format_department_summary,
    format_doctor_summary,
    get_available_slots as _get_available_slots,
    get_department,
    get_doctor,
    recommend_doctors_for_symptoms,
    reschedule_appointment as _reschedule_appointment,
    search_doctors,
    search_faq,
)


@function_tool
async def get_current_datetime() -> str:
    """Return the current date and time in IST, including today's and tomorrow's YYYY-MM-DD dates."""
    return format_ist_tool_response()


@function_tool
async def search_doctor(query: str) -> str:
    """Search doctors by name, specialty, department, or symptoms."""
    matches = search_doctors(query)
    if not matches:
        return f"No doctors found matching '{query}'."
    if len(matches) == 1:
        return format_doctor_summary(matches[0])
    lines = [f"Found {len(matches)} doctors:"]
    lines.extend(f"- {format_doctor_summary(doctor)}" for doctor in matches)
    return " ".join(lines)


@function_tool
async def recommend_doctor(symptoms: str) -> str:
    """Recommend the best doctor when the caller describes symptoms. Returns one clear suggestion."""
    matches = recommend_doctors_for_symptoms(symptoms)
    if not matches:
        return (
            f"No specialist matched for '{symptoms}'. "
            "For urgent symptoms, direct the caller to Emergency. "
            "Otherwise ask one brief follow-up about their main concern."
        )
    best = matches[0]
    return (
        f"Recommend {best['name']} ({best['id']}) — {best['specialty']}. "
        f"{best.get('bio', '')} "
        "Proceed to check availability for the caller's preferred date."
    )


@function_tool
async def get_available_slots(doctor_id: str, appointment_date: str) -> str:
    """List open appointment times for a doctor on a date (YYYY-MM-DD)."""
    try:
        slots = _get_available_slots(doctor_id, appointment_date)
    except ValueError as exc:
        return str(exc)
    if not slots:
        return f"No open slots for {doctor_id} on {appointment_date}."
    preview = ", ".join(
        datetime.strptime(slot, "%Y-%m-%d %H:%M").strftime("%I:%M %p")
        for slot in slots[:6]
    )
    suffix = f" and {len(slots) - 6} more" if len(slots) > 6 else ""
    return f"Open slots on {appointment_date}: {preview}{suffix}. Use YYYY-MM-DD HH:MM to book."


@function_tool
async def book_appointment(
    doctor_id: str,
    appointment_datetime: str,
    patient_name: str,
    patient_phone: str,
) -> str:
    """Book an appointment. Datetime format: YYYY-MM-DD HH:MM (24-hour). Only after patient picks a slot."""
    try:
        result = _book_appointment(
            doctor_id, appointment_datetime, patient_name, patient_phone
        )
    except ValueError as exc:
        return str(exc)
    return result["message"]


@function_tool
async def reschedule_appointment(appointment_id: str, new_appointment_datetime: str) -> str:
    """Reschedule an existing appointment to a new YYYY-MM-DD HH:MM time."""
    try:
        result = _reschedule_appointment(appointment_id, new_appointment_datetime)
    except ValueError as exc:
        return str(exc)
    return result["message"]


@function_tool
async def cancel_appointment(appointment_id: str) -> str:
    """Cancel a scheduled appointment by confirmation ID (e.g. APT-ABC12345)."""
    try:
        result = _cancel_appointment(appointment_id)
    except ValueError as exc:
        return str(exc)
    return result["message"]


@function_tool
async def hospital_faq(query: str) -> str:
    """Answer common hospital questions about parking, hours, insurance, and policies."""
    matches = search_faq(query)
    if not matches:
        return f"No FAQ entry found for '{query}'. Offer to connect the caller with the front desk."
    best = matches[0]
    return f"{best['question']} {best['answer']}"


@function_tool
async def department_information(department_name: str) -> str:
    """Get location, hours, and contact info for a hospital department."""
    department = get_department(department_name)
    if department is None:
        return f"No department found matching '{department_name}'."
    return format_department_summary(department)


@function_tool
async def doctor_information(doctor_id: str) -> str:
    """Get a doctor's specialty, department, bio, and weekly schedule."""
    doctor = get_doctor(doctor_id)
    if doctor is None:
        return f"No doctor found matching '{doctor_id}'."
    days = ", ".join(day.title() for day in doctor.get("available_days", []))
    return (
        f"{doctor['name']} ({doctor['id']}) — {doctor['specialty']} in "
        f"{doctor['department']}. {doctor.get('bio', '')} Available: {days}."
    )


@function_tool
async def check_doctor_availability(doctor_id: str, appointment_date: str) -> str:
    """Check whether a doctor has open appointments on a date (YYYY-MM-DD)."""
    try:
        result = _check_doctor_availability(doctor_id, appointment_date)
    except ValueError as exc:
        return str(exc)
    return str(result["message"])


RECEPTIONIST_TOOLS = [
    get_current_datetime,
    search_doctor,
    recommend_doctor,
    get_available_slots,
    book_appointment,
    reschedule_appointment,
    cancel_appointment,
    hospital_faq,
    department_information,
    doctor_information,
    check_doctor_availability,
]
