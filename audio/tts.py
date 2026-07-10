"""Text-to-speech using Kokoro-82M."""

from __future__ import annotations

import logging
from collections.abc import Iterator

import numpy as np

from src.config import settings

logger = logging.getLogger(__name__)

KOKORO_82M_WEIGHTS = "kokoro-v1_0.pth"


class KokoroTTS:
    """Kokoro-82M — 82M-parameter local TTS from hexgrad/Kokoro-82M."""

    SAMPLE_RATE = 24_000

    def __init__(self) -> None:
        from kokoro import KModel, KPipeline

        device = None if settings.kokoro_device == "auto" else settings.kokoro_device
        model_dir = settings.kokoro_model_dir
        config_path = model_dir / "config.json"
        weights_path = model_dir / KOKORO_82M_WEIGHTS

        if config_path.exists() and weights_path.exists():
            logger.info("Loading Kokoro-82M from %s ...", model_dir)
            model = KModel(config=str(config_path), model=str(weights_path))
            self._pipeline = KPipeline(
                lang_code=settings.kokoro_lang,
                model=model,
                repo_id=settings.kokoro_repo_id,
                device=device,
            )
        else:
            logger.info("Loading Kokoro-82M from HuggingFace (%s) ...", settings.kokoro_repo_id)
            self._pipeline = KPipeline(
                lang_code=settings.kokoro_lang,
                repo_id=settings.kokoro_repo_id,
                device=device,
            )

        self._voice = self._resolve_voice(model_dir)
        self._speed = settings.kokoro_speed

    def _resolve_voice(self, model_dir) -> str:
        local_voice = model_dir / "voices" / f"{settings.kokoro_voice}.pt"
        if local_voice.exists():
            return str(local_voice)
        return settings.kokoro_voice

    def synthesize_stream(self, text: str) -> Iterator[tuple[np.ndarray, int]]:
        """Yield one audio chunk per Kokoro sentence segment."""
        for result in self._pipeline(text, voice=self._voice, speed=self._speed):
            audio = result.audio
            if audio is not None:
                yield np.asarray(audio, dtype=np.float32), self.SAMPLE_RATE

    def synthesize(self, text: str) -> tuple[np.ndarray, int]:
        chunks: list[np.ndarray] = []
        for audio, _ in self.synthesize_stream(text):
            chunks.append(audio)
        if not chunks:
            return np.zeros(0, dtype=np.float32), self.SAMPLE_RATE
        return np.concatenate(chunks), self.SAMPLE_RATE


def create_tts() -> KokoroTTS:
    return KokoroTTS()
