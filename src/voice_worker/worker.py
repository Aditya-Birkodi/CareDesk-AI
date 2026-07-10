"""LiveKit agent worker entrypoint."""

from __future__ import annotations

import logging
import sys
from pathlib import Path

from livekit.agents import AgentServer, AgentSession, JobContext, JobProcess, cli, stt
from livekit.plugins import openai, silero

ROOT = Path(__file__).resolve().parent.parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from audio.stt import SpeechToText  # noqa: E402
from audio.tts import create_tts  # noqa: E402
from src.config import settings  # noqa: E402
from src.voice_worker.plugins.stt_whisper import FasterWhisperSTT  # noqa: E402
from src.voice_worker.plugins.tts_kokoro import KokoroTTSPlugin  # noqa: E402
from src.voice_worker.receptionist_agent import ReceptionistAgent  # noqa: E402
from src.store.call_log import end_session, log_turn, start_session  # noqa: E402

logger = logging.getLogger(__name__)

server = AgentServer(
    ws_url=settings.livekit_url,
    api_key=settings.livekit_api_key,
    api_secret=settings.livekit_api_secret,
)


def prewarm(proc: JobProcess) -> None:
    proc.userdata["vad"] = silero.VAD.load()
    proc.userdata["stt_engine"] = SpeechToText()
    proc.userdata["tts_engine"] = create_tts()


server.setup_fnc = prewarm


def _session_id_from_room(room_name: str) -> str:
    prefix = "call-"
    if room_name.startswith(prefix):
        return room_name[len(prefix) :]
    return room_name


@server.rtc_session()
async def entrypoint(ctx: JobContext) -> None:
    await ctx.connect()

    session_id = _session_id_from_room(ctx.room.name)
    start_session(session_id)

    vad = ctx.proc.userdata["vad"]
    whisper = FasterWhisperSTT(ctx.proc.userdata["stt_engine"])
    stt_adapter = stt.StreamAdapter(stt=whisper, vad=vad)
    kokoro = KokoroTTSPlugin(ctx.proc.userdata["tts_engine"])

    ollama_url = settings.ollama_base_url.rstrip("/") + "/v1"

    session = AgentSession(
        vad=vad,
        stt=stt_adapter,
        llm=openai.LLM.with_ollama(
            model=settings.ollama_model,
            base_url=ollama_url,
            temperature=0.3,
        ),
        tts=kokoro,
    )

    pending_user: dict[str, str | None] = {"text": None}

    @session.on("user_input_transcribed")
    def _on_user_transcript(ev) -> None:
        if ev.is_final and ev.transcript.strip():
            pending_user["text"] = ev.transcript.strip()

    @session.on("conversation_item_added")
    def _on_conversation_item(ev) -> None:
        item = ev.item
        if not hasattr(item, "role") or item.role != "assistant":
            return
        agent_text = item.text_content
        if not agent_text:
            return
        user_text = pending_user["text"] or ""
        if user_text:
            log_turn(session_id, user_text, agent_text)
            pending_user["text"] = None

    @session.on("close")
    def _on_close(_ev) -> None:
        end_session(session_id)

    agent = ReceptionistAgent()
    await session.start(agent=agent, room=ctx.room)


def run() -> None:
    cli.run_app(server)


if __name__ == "__main__":
    run()
