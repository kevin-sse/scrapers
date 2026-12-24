"""Paylocity company job boards (architecture/sites/paylocity.md).

A board's name is a GUID. One page per company holds every job as JSON.
"""

from __future__ import annotations

import json
import re
from typing import Any

from scrapers.core.ids import make_id
from scrapers.core.job import Job
from scrapers.core.location import Place, classify, country_code
from scrapers.http import Http, HttpError
from scrapers.sources.base import FetchResult, board_list, obj, text, utc_date
from scrapers.sources.greenhouse import fetch_boards

BOARD = "https://recruiting.paylocity.com/recruiting/jobs/All/{board}"
JOB = "https://recruiting.paylocity.com/Recruiting/Jobs/Details/{id}"
_DATA = re.compile(r"window\.pageData\s*=\s*(\{.*?\});?\s*</script>", re.S)
_GUID = r"([0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12})"
# The privacy link names the company's main board; "All Jobs" may be one brand's part of it.
_BOARD_LINKS = (
    re.compile(r"PrivacyPolicy/List\?key=" + _GUID),
    re.compile("jobs/All/" + _GUID, re.I),
)


class Paylocity:
    name = "paylocity"
    option_keys = frozenset({"boards", "max_boards"})
    used_fields = frozenset(
        {"JobId", "JobTitle", "LocationName", "PublishedDate", "JobLocation", "IsRemote"}
        | {"IsInternal"}
    )
    known_fields = frozenset(
        {"ShouldDisplayLocation", "Description", "HiringDepartment", "IndeedRemoteType"}
    )

    def fetch(self, http: Http, options: dict[str, Any]) -> FetchResult:
        return fetch_boards(self.name, http, board_list(options), self._board)

    def _board(self, http: Http, board: str, company: str, result: FetchResult) -> None:
        url = BOARD.format(board=board.lower())
        page = http.get_text(url)
        m = _DATA.search(page)
        if m is None:
            if "Job Not Found" in page:  # an unknown board, answered with 200
                raise HttpError(url, 404)
            raise HttpError(url, 200, "page changed: no pageData")
        data = json.loads(m.group(1))
        name = text(data.get("ModuleTitle")) or company
        for item in data.get("Jobs") or []:
            if isinstance(item, dict) and (job := parse(item, name)):
                result.saw(item, "PublishedDate")
                result.jobs.append(job)


def parse(item: dict[str, Any], company: str) -> Job | None:
    source_id, title = str(item.get("JobId") or ""), text(item.get("JobTitle"))
    if not source_id or not title or item.get("IsInternal") is True:
        return None
    where = obj(item.get("JobLocation"))
    city = ", ".join(x for k in ("City", "State") if (x := text(where.get(k))))
    location = city or text(item.get("LocationName"))
    code = country_code(text(where.get("Country")))
    mode = "remote" if item.get("IsRemote") is True else "onsite"
    url = JOB.format(id=source_id)
    return Job(
        site="paylocity",
        job_id=make_id("pcy", source_id),
        title=title,
        job_url=url,
        apply_links=[url],
        company=company,
        location=f"Remote ({location})" if mode == "remote" and location else location,
        places=[Place(mode, frozenset({code}) if code else classify(location).countries)],
        work_mode=mode,
        posted_at=utc_date(item.get("PublishedDate")),
    )


def board_of(job_page: str) -> str | None:
    """The company's board GUID, from one of its job pages; None once the job is closed."""
    for pattern in _BOARD_LINKS:
        if m := pattern.search(job_page):
            return m.group(1).lower()
    return None
