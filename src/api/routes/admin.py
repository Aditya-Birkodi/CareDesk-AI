"""Admin dashboard and management endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query

from src.api.deps import get_current_admin
from src.api.schemas import (
    AvailabilityUpdateRequest,
    DepartmentCreateRequest,
    DepartmentUpdateRequest,
    DoctorCreateRequest,
    DoctorUpdateRequest,
)
from src.store.appointments import appointment_stats, get_slot_schedule, list_appointments
from src.store.call_log import call_stats, list_sessions, list_turns
from src.store.catalog import (
    create_department,
    create_doctor,
    delete_department,
    delete_doctor,
    list_departments,
    list_doctors,
    update_department,
    update_doctor,
    update_doctor_availability,
)

router = APIRouter(
    prefix="/admin",
    tags=["admin"],
    dependencies=[Depends(get_current_admin)],
)


@router.get("/stats")
async def admin_stats():
    return {
        "appointments": appointment_stats(),
        "calls": call_stats(),
    }


@router.get("/appointments")
async def admin_appointments(
    status: str | None = Query(default=None),
    limit: int = Query(default=200, ge=1, le=500),
):
    return {"appointments": list_appointments(status=status, limit=limit)}


@router.get("/slots")
async def admin_slots(
    doctor_id: str = Query(...),
    date: str = Query(..., description="YYYY-MM-DD"),
):
    try:
        return get_slot_schedule(doctor_id, date)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/calls")
async def admin_calls(
    session_id: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
):
    return {
        "sessions": list_sessions(limit=limit),
        "turns": list_turns(session_id=session_id, limit=100),
    }


@router.get("/doctors")
async def admin_list_doctors():
    return {"doctors": list_doctors()}


@router.post("/doctors")
async def admin_create_doctor(body: DoctorCreateRequest):
    try:
        doctor = create_doctor(body.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"doctor": doctor}


@router.put("/doctors/{doctor_id}")
async def admin_update_doctor(doctor_id: str, body: DoctorUpdateRequest):
    try:
        doctor = update_doctor(doctor_id, body.model_dump(exclude_unset=True))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"doctor": doctor}


@router.patch("/doctors/{doctor_id}/availability")
async def admin_update_availability(doctor_id: str, body: AvailabilityUpdateRequest):
    try:
        doctor = update_doctor_availability(
            doctor_id,
            body.available_days,
            slot_start=body.slot_start,
            slot_end=body.slot_end,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"doctor": doctor}


@router.delete("/doctors/{doctor_id}")
async def admin_delete_doctor(doctor_id: str):
    try:
        delete_doctor(doctor_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"message": f"Deleted doctor {doctor_id}"}


@router.get("/departments")
async def admin_list_departments():
    return {"departments": list_departments()}


@router.post("/departments")
async def admin_create_department(body: DepartmentCreateRequest):
    try:
        department = create_department(body.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"department": department}


@router.put("/departments/{name}")
async def admin_update_department(name: str, body: DepartmentUpdateRequest):
    try:
        department = update_department(name, body.model_dump(exclude_unset=True))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"department": department}


@router.delete("/departments/{name}")
async def admin_delete_department(name: str):
    try:
        delete_department(name)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"message": f"Deleted department {name}"}


@router.post("/seed")
async def admin_seed_catalog(force: bool = False):
    """Re-seed doctors and departments from built-in defaults."""
    from src.store.catalog_db import seed_catalog

    result = seed_catalog(force=force)
    return {"message": "Catalog seed complete", **result}
