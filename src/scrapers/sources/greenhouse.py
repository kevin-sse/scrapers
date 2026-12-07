"""Greenhouse company job boards (architecture/sites/greenhouse.md).

One public call per company returns its whole board. Greenhouse has no company
directory, so the boards come from the site's `source.boards` list.
"""

from __future__ import annotations

import html
from typing import Any

from scrapers.core.ids import make_id
from scrapers.core.job import Job
from scrapers.core.location import classify
from scrapers.http import Http, HttpError
from scrapers.sources.base import FetchResult, board_list, obj, text, utc_date

URL = "https://boards-api.greenhouse.io/v1/boards/{board}/jobs"


class Greenhouse:
    name = "greenhouse"
    option_keys = frozenset({"boards"})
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


def fetch_boards(site: str, http: Http, boards: list[tuple[str, str]], read: Any) -> FetchResult:
    """Read every board; a board that is gone is noted, never a failure of the site."""
    result = FetchResult(complete=True)
    gone: list[str] = []
    for board, company in boards:
        try:
            read(http, board, company, result)
        except HttpError as e:
            if e.status != 404:
                raise
            gone.append(board)
    result.notes.append(f"boards {len(boards) - len(gone)}")
    if gone:
        result.notes.append(f"boards gone: {', '.join(gone)}"[:200])
    if boards and len(gone) == len(boards):
        raise ValueError(f"{site}: every board answered 404")
    return result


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
        location=location,
        places=[place],
        work_mode=place.work_mode,
        posted_at=utc_date(item.get("first_published")),
        description_html=html.unescape(text(item.get("content"))),  # escaped twice by the API
    )
