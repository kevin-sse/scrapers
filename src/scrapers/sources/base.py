"""What a source adapter is: API responses in, Job records out.

Filtering, repeat checks and writing belong to the run loop, so every source
gets the same rules.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from typing import Any, Protocol

from scrapers.core.clock import sheet_date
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
    # Top-level field names seen in the raw items, to notice when the site changes.
    fields_seen: set[str] = field(default_factory=set)

    def saw(self, item: Mapping[str, Any], posted_key: str) -> None:
        """Note one raw item (before any filtering): its fields and posting time."""
        self.fields_seen.update(item.keys())
        dt = utc_datetime(item.get(posted_key))
        if dt and (self.oldest_posted is None or dt < self.oldest_posted):
            self.oldest_posted = dt


class Source(Protocol):
    name: str
    option_keys: frozenset[str]
    # Fields the adapter reads; one missing means the site changed and parsing may be wrong.
    used_fields: frozenset[str]
    # Every field seen when the site's page was last checked; others are reported as new.
    known_fields: frozenset[str]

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
    """The posting's date in the sheets' time zone (US Central)."""
    dt = utc_datetime(value)
    return sheet_date(dt) if dt else None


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


def field_changes(source: Source, result: FetchResult) -> tuple[list[str], list[str]]:
    """(used fields now missing, fields never seen before); empty when nothing was fetched."""
    if not result.fields_seen:
        return [], []
    missing = sorted(source.used_fields - result.fields_seen)
    new = sorted(result.fields_seen - source.known_fields - source.used_fields)
    return missing, new
