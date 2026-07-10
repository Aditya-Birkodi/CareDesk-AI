"""Authentication endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status

from src.api.auth import create_access_token
from src.api.deps import get_current_admin
from src.api.schemas import (
    AdminProfileUpdate,
    LoginRequest,
    LoginResponse,
    PasswordChangeRequest,
)
from src.store.admin_users import (
    authenticate,
    change_admin_password,
    update_admin_profile,
)

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=LoginResponse)
async def login(body: LoginRequest) -> LoginResponse:
    admin = authenticate(body.email, body.password)
    if admin is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )
    token = create_access_token(admin["id"], admin["email"])
    return LoginResponse(access_token=token, admin=admin)


@router.get("/me")
async def get_me(admin: dict = Depends(get_current_admin)) -> dict:
    return {"admin": admin}


@router.put("/me")
async def update_me(
    body: AdminProfileUpdate,
    admin: dict = Depends(get_current_admin),
) -> dict:
    try:
        updated = update_admin_profile(
            admin["id"],
            name=body.name,
            email=body.email,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"admin": updated}


@router.post("/change-password")
async def change_password(
    body: PasswordChangeRequest,
    admin: dict = Depends(get_current_admin),
) -> dict:
    try:
        change_admin_password(admin["id"], body.current_password, body.new_password)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"message": "Password updated successfully"}
