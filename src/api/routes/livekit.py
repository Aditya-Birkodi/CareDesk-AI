"""LiveKit room token issuance."""

from __future__ import annotations

import uuid

from fastapi import APIRouter
from livekit import api

from src.api.schemas import LiveKitTokenResponse
from src.config import settings

router = APIRouter(prefix="/livekit", tags=["livekit"])


@router.post("/token", response_model=LiveKitTokenResponse)
async def create_livekit_token() -> LiveKitTokenResponse:
    session_id = str(uuid.uuid4())
    room_name = f"call-{session_id}"

    token = (
        api.AccessToken(settings.livekit_api_key, settings.livekit_api_secret)
        .with_identity(f"user-{uuid.uuid4().hex[:8]}")
        .with_name("Patient")
        .with_grants(
            api.VideoGrants(
                room_join=True,
                room=room_name,
                can_publish=True,
                can_subscribe=True,
            )
        )
        .with_room_config(
            api.RoomConfiguration(
                metadata=session_id,
            )
        )
        .to_jwt()
    )

    return LiveKitTokenResponse(
        token=token,
        url=settings.livekit_url,
        room_name=room_name,
        session_id=session_id,
    )
