"""Aggregate API v1 router."""

from __future__ import annotations

from fastapi import APIRouter

from src.api.routes import admin, appointments, auth, catalog, chat, health, livekit

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(catalog.router)
api_router.include_router(appointments.router)
api_router.include_router(chat.router)
api_router.include_router(livekit.router)
api_router.include_router(admin.router)
