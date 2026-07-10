"""Pydantic request/response models for the REST API."""

from __future__ import annotations

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: str
    version: str


class HospitalConfigResponse(BaseModel):
    name: str
    opening_greeting: str
    timezone: str


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    session_id: str | None = None


class ChatResponse(BaseModel):
    session_id: str
    reply: str


class BookAppointmentRequest(BaseModel):
    doctor_id: str
    appointment_datetime: str
    patient_name: str = Field(min_length=1, max_length=120)
    patient_phone: str = Field(min_length=5, max_length=30)


class RescheduleAppointmentRequest(BaseModel):
    new_appointment_datetime: str


class SlotsQuery(BaseModel):
    doctor_id: str
    date: str


class LoginRequest(BaseModel):
    email: str = Field(min_length=3, max_length=200)
    password: str = Field(min_length=4, max_length=200)


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    admin: dict


class AdminProfileUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    email: str | None = Field(default=None, min_length=3, max_length=200)


class PasswordChangeRequest(BaseModel):
    current_password: str = Field(min_length=4, max_length=200)
    new_password: str = Field(min_length=6, max_length=200)


class DoctorCreateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    specialty: str = Field(min_length=1, max_length=120)
    department: str = Field(min_length=1, max_length=120)
    bio: str = ""
    id: str | None = None
    symptoms: list[str] | None = None
    available_days: list[str] = Field(default_factory=list)
    slot_start: str = "09:00"
    slot_end: str = "18:00"


class DoctorUpdateRequest(BaseModel):
    name: str | None = None
    specialty: str | None = None
    department: str | None = None
    bio: str | None = None
    symptoms: list[str] | None = None
    available_days: list[str] | None = None
    slot_start: str | None = None
    slot_end: str | None = None


class AvailabilityUpdateRequest(BaseModel):
    available_days: list[str] = Field(min_length=1)
    slot_start: str = "09:00"
    slot_end: str = "18:00"


class DepartmentCreateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    description: str = ""
    location: str = ""
    hours: str = ""
    phone: str = ""


class DepartmentUpdateRequest(BaseModel):
    name: str | None = None
    description: str | None = None
    location: str | None = None
    hours: str | None = None
    phone: str | None = None


class LiveKitTokenResponse(BaseModel):
    token: str
    url: str
    room_name: str
    session_id: str

