"""Appointment REST endpoints."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query

from src.api.schemas import BookAppointmentRequest, RescheduleAppointmentRequest
from src.store.appointments import (
    book_appointment,
    cancel_appointment,
    check_doctor_availability,
    get_available_slots,
    list_appointments,
    reschedule_appointment,
)
from src.store.catalog import get_doctor

router = APIRouter(prefix="/appointments", tags=["appointments"])


@router.get("")
async def get_appointments(
    status: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=500),
):
    return {"appointments": list_appointments(status=status, limit=limit)}


@router.get("/slots")
async def available_slots(
    doctor_id: str = Query(...),
    date: str = Query(..., description="YYYY-MM-DD"),
):
    try:
        slots = get_available_slots(doctor_id, date)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    doctor = get_doctor(doctor_id)
    return {
        "doctor_id": doctor_id,
        "doctor_name": doctor["name"] if doctor else doctor_id,
        "date": date,
        "slots": slots,
    }


@router.get("/availability")
async def doctor_availability(
    doctor_id: str = Query(...),
    date: str = Query(..., description="YYYY-MM-DD"),
):
    try:
        return check_doctor_availability(doctor_id, date)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("")
async def create_appointment(body: BookAppointmentRequest):
    try:
        result = book_appointment(
            body.doctor_id,
            body.appointment_datetime,
            body.patient_name,
            body.patient_phone,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return result


@router.post("/{appointment_id}/reschedule")
async def reschedule(appointment_id: str, body: RescheduleAppointmentRequest):
    try:
        return reschedule_appointment(appointment_id, body.new_appointment_datetime)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/{appointment_id}/cancel")
async def cancel(appointment_id: str):
    try:
        return cancel_appointment(appointment_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
