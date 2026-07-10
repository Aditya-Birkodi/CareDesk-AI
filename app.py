#!/usr/bin/env python3
"""SDM Hospital AI Receptionist — application entry point."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def run_server() -> None:
    from src.log import setup_logging
    from src.web.server import run

    setup_logging()
    run()


def run_agent() -> None:
    from src.log import setup_logging
    from src.voice_worker.worker import run

    setup_logging()
    # LiveKit CLI expects: worker.py dev|start|...
    sys.argv = [sys.argv[0], *(sys.argv[2:] or ["dev"])]
    run()


def main() -> None:
    if len(sys.argv) > 1 and sys.argv[1] == "agent":
        run_agent()
        return

    parser = argparse.ArgumentParser(description="SDM Hospital AI Receptionist")
    sub = parser.add_subparsers(dest="command")
    sub.add_parser("serve", help="Start FastAPI backend (REST + LiveKit tokens)")
    args = parser.parse_args()
    run_server()


if __name__ == "__main__":
    main()
