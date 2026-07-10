"""Health and configuration endpoints."""

from __future__ import annotations

from fastapi import APIRouter

from src.api.schemas import HealthResponse, HospitalConfigResponse
from src.config import settings

router = APIRouter(tags=["health"])

API_VERSION = "1.0.0"


@router.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    return HealthResponse(status="ok", version=API_VERSION)


@router.get("/config", response_model=HospitalConfigResponse)
async def hospital_config() -> HospitalConfigResponse:
    return HospitalConfigResponse(
        name="SDM Multispeciality Hospital",
        opening_greeting=settings.opening_greeting,
        timezone=settings.timezone,
    )
