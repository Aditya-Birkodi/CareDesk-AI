"""IST date/time helpers — single source of truth for the receptionist."""

from __future__ import annotations

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from src.config import settings

IST = ZoneInfo("Asia/Kolkata")


def get_tz() -> ZoneInfo:
    """Hospital timezone (defaults to Asia/Kolkata / IST)."""
    return ZoneInfo(settings.timezone)


def now_ist() -> datetime:
    return datetime.now(get_tz())


def format_ist_display(dt: datetime | None = None) -> str:
    dt = dt or now_ist()
    return dt.strftime("%A, %B %d, %Y at %I:%M %p IST")


def format_ist_context(dt: datetime | None = None) -> str:
    """Compact reference block for the LLM."""
    dt = dt or now_ist()
    tomorrow = dt + timedelta(days=1)
    return (
        f"Current date and time: {format_ist_display(dt)}\n"
        f"Today's date (YYYY-MM-DD): {dt.strftime('%Y-%m-%d')}\n"
        f"Tomorrow's date (YYYY-MM-DD): {tomorrow.strftime('%Y-%m-%d')}"
    )


def format_ist_tool_response(dt: datetime | None = None) -> str:
    """Rich response for get_current_datetime tool."""
    dt = dt or now_ist()
    tomorrow = dt + timedelta(days=1)
    return (
        f"{format_ist_display(dt)}. "
        f"Today is {dt.strftime('%Y-%m-%d')} ({dt.strftime('%A')}). "
        f"Tomorrow is {tomorrow.strftime('%Y-%m-%d')} ({tomorrow.strftime('%A')})."
    )
