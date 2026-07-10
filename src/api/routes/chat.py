"""Text chat endpoint (non-voice)."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, HTTPException

from src.agent import chat
from src.api.schemas import ChatRequest, ChatResponse

router = APIRouter(prefix="/chat", tags=["chat"])


def _get_agent():
    from src.web.server import agent

    if agent is None:
        raise HTTPException(status_code=503, detail="Agent not ready")
    return agent


@router.post("", response_model=ChatResponse)
async def text_chat(body: ChatRequest) -> ChatResponse:
    session_id = body.session_id or str(uuid.uuid4())
    reply = chat(_get_agent(), session_id, body.message.strip())
    return ChatResponse(session_id=session_id, reply=reply)
