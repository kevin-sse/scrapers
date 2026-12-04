"""What a source adapter is: API responses in, Job records out.

Filtering, repeat checks and writing belong to the run loop, so every source
gets the same rules.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from typing import Any, Protocol

from scrapers.core.job import Job
from scrapers.http import Http


@dataclass
class FetchResult:
    jobs: list[Job] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)  # short facts for last_counts / the log
    # Oldest posting time in the response: how far back the site's feed reaches.
    oldest_posted: datetime | None = None
    # True when the fetch read everything the site has for our query, so no window applies.
    complete: bool = False

    def saw(self, value: object) -> None:
        """Note one raw item's posting time (before any filtering)."""
        dt = utc_datetime(value)
        if dt and (self.oldest_posted is None or dt < self.oldest_posted):
            self.oldest_posted = dt


class Source(Protocol):
    name: str
    option_keys: frozenset[str]

    def fetch(self, http: Http, options: dict[str, Any]) -> FetchResult: ...


def utc_datetime(value: object) -> datetime | None:
    """UTC time from an ISO 8601 string; a string with no zone counts as UTC."""
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        dt = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


def utc_date(value: object) -> date | None:
    dt = utc_datetime(value)
    return dt.date() if dt else None


def text(value: object) -> str:
    return value.strip() if isinstance(value, str) else ""


def repair_text(value: str) -> str:
    """Undo UTF-8 text that was decoded as Latin-1 ("â\x80\x93" → "–").

    Only applied when the result decodes cleanly, so real Latin-1 text such as
    "Zürich" is left alone.
    """
    if not any("\x80" <= ch <= "\xff" for ch in value):
        return value
    try:
        return value.encode("latin-1").decode("utf-8")
    except (UnicodeEncodeError, UnicodeDecodeError):
        return value
