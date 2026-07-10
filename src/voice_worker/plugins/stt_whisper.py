"""Custom Faster-Whisper STT plugin for LiveKit Agents."""

from __future__ import annotations

import asyncio

import numpy as np
from livekit import rtc
from livekit.agents import stt, utils
from livekit.agents.language import LanguageCode
from livekit.agents.stt import SpeechData, SpeechEvent, SpeechEventType, STTCapabilities
from livekit.agents.types import NOT_GIVEN, APIConnectOptions, NotGivenOr
from livekit.agents.utils import shortuuid

from audio.stt import SpeechToText
from src.config import settings


def _frame_to_float32(frame: rtc.AudioFrame) -> np.ndarray:
    samples = np.frombuffer(frame.data, dtype=np.int16).astype(np.float32)
    if frame.num_channels > 1:
        samples = samples.reshape(-1, frame.num_channels).mean(axis=1)
    return samples / 32768.0


def _resample_to_target(audio: np.ndarray, sample_rate: int, target_rate: int) -> np.ndarray:
    if sample_rate == target_rate or len(audio) == 0:
        return audio
    resampler = rtc.AudioResampler(
        input_rate=sample_rate,
        output_rate=target_rate,
        num_channels=1,
        quality=rtc.AudioResamplerQuality.QUICK,
    )
    pcm = (np.clip(audio, -1.0, 1.0) * 32767).astype(np.int16).tobytes()
    frame = rtc.AudioFrame(
        data=pcm,
        sample_rate=sample_rate,
        num_channels=1,
        samples_per_channel=len(audio),
    )
    out_frames = resampler.push(frame)
    if not out_frames:
        return audio
    merged = utils.combine_frames(out_frames)
    return _frame_to_float32(merged)


def _buffer_to_audio(buffer: utils.AudioBuffer) -> tuple[np.ndarray, int]:
    frame = utils.combine_frames(buffer) if isinstance(buffer, list) else buffer
    audio = _frame_to_float32(frame)
    target_rate = settings.sample_rate
    if frame.sample_rate != target_rate:
        audio = _resample_to_target(audio, frame.sample_rate, target_rate)
    return audio.astype(np.float32), target_rate


class FasterWhisperSTT(stt.STT):
    def __init__(self, engine: SpeechToText) -> None:
        super().__init__(
            capabilities=STTCapabilities(
                streaming=False,
                interim_results=False,
            )
        )
        self._engine = engine

    @property
    def model(self) -> str:
        return settings.whisper_model

    @property
    def provider(self) -> str:
        return "faster-whisper"

    async def _recognize_impl(
        self,
        buffer: utils.AudioBuffer,
        *,
        language: NotGivenOr[str] = NOT_GIVEN,
        conn_options: APIConnectOptions,
    ) -> SpeechEvent:
        audio, _ = _buffer_to_audio(buffer)
        loop = asyncio.get_event_loop()
        text = await loop.run_in_executor(None, self._engine.transcribe, audio)
        return SpeechEvent(
            type=SpeechEventType.FINAL_TRANSCRIPT,
            request_id=shortuuid(),
            alternatives=[
                SpeechData(
                    language=LanguageCode("en"),
                    text=text,
                )
            ],
        )
