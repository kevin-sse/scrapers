"""What a source adapter is: API responses in, Job records out.

Filtering, repeat checks and writing belong to the run loop, so every source
gets the same rules.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from typing import Any, Protocol, runtime_checkable

from scrapers.core.clock import sheet_date
from scrapers.core.job import Job
from scrapers.core.location import Place, classify, country_code
from scrapers.http import Http


@dataclass
class BoardPoll:
    """One company board's poll: `ok`, `gone` (404) or `error` (timeout, 429, 5xx)."""

    status: str
    job_ids: list[str] = field(default_factory=list)
    name: str = ""  # the company name when the API gives one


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
    # Company board sites: each board polled, by board name.
    boards: dict[str, BoardPoll] = field(default_factory=dict)
    # Sites searched by title: the job titles each finished search returned, repeats included.
    searched: dict[str, list[str]] = field(default_factory=dict)
    cut_off: str = ""  # the search a rate limit stopped part way

    def saw(self, item: Mapping[str, Any], posted_key: str) -> None:
        """Note one raw item (before any filtering): its fields and posting time."""
        self.fields_seen.update(item.keys())
        dt = utc_datetime(item.get(posted_key))
        if dt and (self.oldest_posted is None or dt < self.oldest_posted):
            self.oldest_posted = dt


def combine(results: Iterable[FetchResult]) -> FetchResult:
    """The fetches of one site's searches as one result, each job once."""
    results = list(results)
    jobs: dict[str, Job] = {}
    out = FetchResult(complete=all(r.complete for r in results))
    for r in results:
        for job in r.jobs:
            jobs.setdefault(job.job_id, job)
        out.notes += [n for n in r.notes if n not in out.notes]
        out.fields_seen |= r.fields_seen
    out.jobs = list(jobs.values())
    # The search that reaches back least decides when jobs start to be missed.
    out.oldest_posted = max((r.oldest_posted for r in results if r.oldest_posted), default=None)
    return out


class Source(Protocol):
    name: str
    option_keys: frozenset[str]
    # Fields the adapter reads; one missing means the site changed and parsing may be wrong.
    used_fields: frozenset[str]
    # Every field seen when the site's page was last checked; others are reported as new.
    known_fields: frozenset[str]

    def fetch(self, http: Http, options: dict[str, Any]) -> FetchResult: ...


@runtime_checkable
class FindsCompanySite(Protocol):
    """A source whose company websites cost one more request each (run.py bounds them)."""

    def company_site(self, http: Http, job: Job) -> str: ...


def utc_datetime(value: object) -> datetime | None:
    """UTC time from ISO 8601 text (no zone counts as UTC) or a Unix time (seconds or ms)."""
    if isinstance(value, int | float) and not isinstance(value, bool) and value > 0:
        return datetime.fromtimestamp(value / 1000 if value > 1e11 else value, UTC)
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        dt = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


def is_recent(value: object, since: datetime) -> bool:
    """Posted after `since`; a job without a readable date counts as recent."""
    posted = utc_datetime(value)
    return posted is None or posted >= since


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


def places_from_names(names: list[str], mode: str | None) -> list[Place]:
    """One place per country or region name as a site lists them ("USA", "Europe", ...)."""
    out: list[Place] = []
    for name in names:
        code = country_code(name)
        if code:
            out.append(Place(mode, frozenset({code})))
        elif name.strip():
            p = classify(name)
            out.append(Place(mode or p.work_mode, p.countries, p.worldwide))
    return out


def board_list(options: dict[str, Any]) -> list[tuple[str, str]]:
    """`source.boards`: board names, or {board: company name} for APIs that omit the name."""
    boards = options.get("boards")
    if isinstance(boards, dict) and all(isinstance(v, str) for v in boards.values()):
        return [(str(k).strip(), v.strip()) for k, v in boards.items() if str(k).strip()]
    if isinstance(boards, list) and all(isinstance(b, str) for b in boards):
        return [(b.strip(), "") for b in boards if b.strip()]
    if boards is None:
        return []
    raise ValueError("source.boards must be a list of board names or {board: company}")


def obj(value: Any) -> dict[str, Any]:
    """A nested JSON object, or an empty one when the field is missing or not an object."""
    return value if isinstance(value, dict) else {}
