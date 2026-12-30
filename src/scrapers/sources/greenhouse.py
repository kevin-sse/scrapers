"""Greenhouse company job boards (architecture/sites/greenhouse.md).

One public call per company returns its whole board. Greenhouse has no company
directory, so the boards come from the site's `source.boards` list.
"""

from __future__ import annotations

import html
from typing import Any
from urllib.parse import urlsplit

from scrapers.core.ids import make_id
from scrapers.core.job import Job
from scrapers.core.location import classify
from scrapers.http import Http, HttpError
from scrapers.sources.base import BoardPoll, FetchResult, board_list, obj, text, utc_date

URL = "https://boards-api.greenhouse.io/v1/boards/{board}/jobs"


class Greenhouse:
    name = "greenhouse"
    option_keys = frozenset({"boards", "max_boards"})
    used_fields = frozenset(
        {"id", "title", "absolute_url", "location", "first_published", "company_name", "content"}
    )
    known_fields = frozenset(
        {"ai_disclaimer", "ai_opt_out_request_url", "application_deadline", "data_compliance"}
        | {"departments", "include_ai_disclaimer", "internal_job_id", "language", "metadata"}
        | {"education", "employment", "offices", "requisition_id", "updated_at"}
    )

    def fetch(self, http: Http, options: dict[str, Any]) -> FetchResult:
        return fetch_boards(self.name, http, board_list(options), self._board)

    def _board(self, http: Http, board: str, company: str, result: FetchResult) -> None:
        data = http.get_json(URL.format(board=board.lower()), {"content": "true"})
        for item in data.get("jobs") or [] if isinstance(data, dict) else []:
            if isinstance(item, dict) and (job := parse(item, board.lower(), company)):
                result.saw(item, "first_published")
                result.jobs.append(job)


class BoardsFailed(ValueError):
    """No board could be read; `result.boards` still says what happened to each."""

    def __init__(self, message: str, result: FetchResult) -> None:
        super().__init__(message)
        self.result = result


def fetch_boards(site: str, http: Http, boards: list[tuple[str, str]], read: Any) -> FetchResult:
    """Read every board. A board that is gone (404) or failing is noted, never a site failure."""
    result = FetchResult(complete=True)
    for board, company in boards:
        before = len(result.jobs)
        try:
            read(http, board, company, result)
        except HttpError as e:
            result.boards[board] = BoardPoll("gone" if e.status == 404 else "error")
            continue
        jobs = result.jobs[before:]
        result.boards[board] = BoardPoll(
            "ok", [j.job_id for j in jobs], jobs[0].company if jobs else ""
        )
    gone = [b for b, p in result.boards.items() if p.status == "gone"]
    failed = [b for b, p in result.boards.items() if p.status == "error"]
    result.notes.append(f"boards {len(boards) - len(gone) - len(failed)}")
    if gone:
        result.notes.append(f"boards gone: {', '.join(gone)}"[:200])
    if failed:
        result.notes.append(f"boards failed: {', '.join(failed)}"[:200])
    if boards and not any(p.status == "ok" for p in result.boards.values()):
        raise BoardsFailed(f"{site}: no board could be read", result)
    return result


def _own_site(url: str) -> str:
    """The company's home page when it shows its jobs on its own `www.` address."""
    host = urlsplit(url).netloc.lower()
    return f"https://{host}/" if host.startswith("www.") else ""


def parse(item: dict[str, Any], board: str, company: str) -> Job | None:
    source_id = str(item.get("id") or "").strip()
    title = text(item.get("title"))
    url = text(item.get("absolute_url"))
    if not source_id or not title or not url:
        return None
    loc = obj(item.get("location"))
    location = text(loc.get("name"))
    place = classify(location)
    return Job(
        site="greenhouse",
        job_id=make_id("gh", f"{board}-{source_id}"),
        title=title,
        job_url=url,
        apply_links=[url],
        company=text(item.get("company_name")) or company or board,
        company_url=_own_site(url),
        location=location,
        places=[place],
        work_mode=place.work_mode,
        posted_at=utc_date(item.get("first_published")),
        description_html=html.unescape(text(item.get("content"))),  # escaped twice by the API
    )
