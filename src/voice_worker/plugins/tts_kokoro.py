"""Custom Kokoro TTS plugin for LiveKit Agents."""

from __future__ import annotations

import asyncio

import numpy as np
from livekit.agents import tts
from livekit.agents.tts import ChunkedStream, TTSCapabilities
from livekit.agents.types import DEFAULT_API_CONNECT_OPTIONS, APIConnectOptions
from livekit.agents.utils import shortuuid

from audio.tts import KokoroTTS
from src.agent import clean_reply


class KokoroTTSPlugin(tts.TTS):
    def __init__(self, engine: KokoroTTS) -> None:
        super().__init__(
            capabilities=TTSCapabilities(streaming=False),
            sample_rate=engine.SAMPLE_RATE,
            num_channels=1,
        )
        self._engine = engine

    @property
    def model(self) -> str:
        return "kokoro-82m"

    @property
    def provider(self) -> str:
        return "kokoro"

    def synthesize(
        self, text: str, *, conn_options: APIConnectOptions = DEFAULT_API_CONNECT_OPTIONS
    ) -> ChunkedStream:
        return _KokoroChunkedStream(tts=self, input_text=text, conn_options=conn_options)


class _KokoroChunkedStream(ChunkedStream):
    async def _run(self, output_emitter: tts.AudioEmitter) -> None:
        output_emitter.initialize(
            request_id=shortuuid(),
            sample_rate=self._tts.sample_rate,
            num_channels=self._tts.num_channels,
            mime_type="audio/pcm",
            stream=False,
        )
        text = clean_reply(self.input_text)
        if not text.strip():
            output_emitter.flush()
            return

        loop = asyncio.get_event_loop()
        engine: KokoroTTS = self._tts._engine  # type: ignore[attr-defined]

        def _synthesize() -> list[tuple[np.ndarray, int]]:
            return list(engine.synthesize_stream(text))

        chunks = await loop.run_in_executor(None, _synthesize)
        for audio, sample_rate in chunks:
            if len(audio) == 0:
                continue
            if sample_rate != self._tts.sample_rate:
                ratio = self._tts.sample_rate / sample_rate
                new_len = int(len(audio) * ratio)
                indices = (np.arange(new_len) / ratio).astype(np.int64)
                indices = np.clip(indices, 0, len(audio) - 1)
                audio = audio[indices]
            pcm = (np.clip(audio, -1.0, 1.0) * 32767).astype(np.int16).tobytes()
            output_emitter.push(pcm)
        output_emitter.flush()
