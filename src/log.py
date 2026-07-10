"""Central logging setup."""

from __future__ import annotations

import logging
import sys

from src.config import settings

# Third-party loggers that dump binary frames, HTTP wire traces, etc.
_QUIET_LOGGERS = (
    "websockets",
    "httpcore",
    "httpx",
    "faster_whisper",
    "urllib3",
    "uvicorn.access",
)


def setup_logging() -> None:
    level = getattr(logging, settings.log_level.upper(), logging.INFO)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
        datefmt="%H:%M:%S",
        stream=sys.stderr,
        force=True,
    )
    for name in ("src", "audio"):
        logging.getLogger(name).setLevel(level)
    for name in _QUIET_LOGGERS:
        logging.getLogger(name).setLevel(logging.WARNING)
