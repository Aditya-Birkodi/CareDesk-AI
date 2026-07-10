"""Speech-to-text using Faster-Whisper."""

from __future__ import annotations

import logging

import numpy as np
from faster_whisper import WhisperModel

from src.config import settings

logger = logging.getLogger(__name__)


class SpeechToText:
    def __init__(self) -> None:
        logger.info("Loading Whisper model '%s'...", settings.whisper_model)
        self._model = WhisperModel(
            settings.whisper_model,
            device=settings.whisper_device,
            compute_type=settings.whisper_compute_type,
        )

    def transcribe(self, audio: np.ndarray) -> str:
        audio = audio.flatten().astype(np.float32)
        segments, _ = self._model.transcribe(
            audio,
            language="en",
            beam_size=5,
            vad_filter=True,
        )
        return " ".join(segment.text.strip() for segment in segments).strip()
