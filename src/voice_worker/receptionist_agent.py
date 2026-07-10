"""LiveKit voice agent for the hospital receptionist."""

from __future__ import annotations

from livekit.agents import Agent, llm

from src.agent import _needs_date_context
from src.config import settings
from src.datetime_util import format_ist_context
from src.voice_worker.tools import RECEPTIONIST_TOOLS


class ReceptionistAgent(Agent):
    def __init__(self) -> None:
        super().__init__(
            instructions=settings.system_prompt,
            tools=RECEPTIONIST_TOOLS,
        )

    async def on_enter(self) -> None:
        await self.session.say(settings.opening_greeting, allow_interruptions=True)

    async def on_user_turn_completed(
        self, turn_ctx: llm.ChatContext, new_message: llm.ChatMessage
    ) -> None:
        text = new_message.text_content or ""
        if _needs_date_context(text):
            new_message.content = (
                f"<current_ist>\n{format_ist_context()}\n</current_ist>\n\n{text}"
            )
