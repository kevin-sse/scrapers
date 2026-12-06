"""The one time zone the sheets use: date tab names, timestamps and posting dates."""

from __future__ import annotations

from datetime import UTC, date, datetime
from zoneinfo import ZoneInfo

SHEET_TZ = ZoneInfo("America/Chicago")  # US Central, daylight saving included


def stamp(dt: datetime) -> str:
    """Central time with its offset, e.g. 2026-12-05T20:22:59-06:00."""
    return dt.astimezone(SHEET_TZ).isoformat(timespec="seconds")


def parse_stamp(text: str) -> datetime | None:
    """A stamp in any ISO form (older ones end in Z); no zone counts as UTC."""
    try:
        dt = datetime.fromisoformat(text.strip().replace("Z", "+00:00"))
    except ValueError:
        return None
    return dt if dt.tzinfo else dt.replace(tzinfo=UTC)


def sheet_date(dt: datetime) -> date:
    return dt.astimezone(SHEET_TZ).date()
