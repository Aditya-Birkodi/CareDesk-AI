"""Hospital catalog endpoints."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query

from src.store.catalog import (
    get_department,
    get_doctor,
    list_departments as all_departments,
    list_doctors as all_doctors,
    list_faq as all_faq,
    search_doctors,
    search_faq,
)

router = APIRouter(prefix="/catalog", tags=["catalog"])


@router.get("/doctors")
async def list_doctors(q: str | None = Query(default=None)):
    if q:
        return {"doctors": search_doctors(q)}
    return {"doctors": all_doctors()}


@router.get("/doctors/{doctor_id}")
async def get_doctor_by_id(doctor_id: str):
    doctor = get_doctor(doctor_id)
    if doctor is None:
        raise HTTPException(status_code=404, detail="Doctor not found")
    return {"doctor": doctor}


@router.get("/departments")
async def list_departments():
    return {"departments": all_departments()}


@router.get("/departments/{name}")
async def get_department_by_name(name: str):
    department = get_department(name)
    if department is None:
        raise HTTPException(status_code=404, detail="Department not found")
    return {"department": department}


@router.get("/faq")
async def list_faq(q: str | None = Query(default=None)):
    if q:
        return {"faq": search_faq(q)}
    return {"faq": all_faq()}
