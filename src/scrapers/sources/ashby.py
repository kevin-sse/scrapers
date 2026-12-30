"""Ashby company job boards (architecture/sites/ashby.md).

One public call per company. The response has no company name, so the
`source.boards` list may map each board to its name. `workplaceType` is the
real remote flag: `isRemote` is also true for hybrid jobs.
"""

from __future__ import annotations

import json
import re
from typing import Any

from scrapers.core.ids import make_id
from scrapers.core.job import Job
from scrapers.core.location import Place, classify, country_code
from scrapers.http import Http
from scrapers.sources.base import FetchResult, board_list, obj, text, utc_date
from scrapers.sources.greenhouse import fetch_boards

URL = "https://api.ashbyhq.com/posting-api/job-board/{board}"
_BOARD = re.compile(r"https://jobs\.ashbyhq\.com/[^/?#]+")
_WEBSITE = re.compile(r'"publicWebsite":("(?:[^"\\]|\\.)*")')
MODES = {"remote": "remote", "hybrid": "hybrid", "onsite": "onsite"}


class Ashby:
    name = "ashby"
    option_keys = frozenset({"boards", "max_boards"})
    used_fields = frozenset(
        {"id", "title", "jobUrl", "applyUrl", "publishedAt", "isListed", "workplaceType"}
        | {"location", "address", "secondaryLocations", "compensation", "descriptionHtml"}
    )
    known_fields = frozenset(
        {"department", "descriptionPlain", "employmentType", "isRemote", "team"}
        | {"shouldDisplayCompensationOnJobPostings"}
    )

    def fetch(self, http: Http, options: dict[str, Any]) -> FetchResult:
        return fetch_boards(self.name, http, board_list(options), self._board)

    def _board(self, http: Http, board: str, company: str, result: FetchResult) -> None:
        data = http.get_json(URL.format(board=board), {"includeCompensation": "true"})
        for item in data.get("jobs") or [] if isinstance(data, dict) else []:
            if not isinstance(item, dict) or item.get("isListed") is False:
                continue
            if job := parse(item, board, company):
                result.saw(item, "publishedAt")
                result.jobs.append(job)

    def company_site(self, http: Http, job: Job) -> str:
        """The website the company entered for its board; only the board's page has it."""
        board = _BOARD.match(job.job_url)
        found = _WEBSITE.search(http.get_text(board.group())) if board else None
        return text(json.loads(found.group(1))) if found else ""


def _place(entry: Any, mode: str | None) -> Place | None:
    if not isinstance(entry, dict):
        return None
    address = obj(entry.get("address"))
    postal = obj(address.get("postalAddress"))
    code = country_code(text(postal.get("addressCountry")))
    place = classify(text(entry.get("location")))
    return Place(
        mode or place.work_mode, frozenset({code}) if code else place.countries, place.worldwide
    )


def parse(item: dict[str, Any], board: str, company: str) -> Job | None:
    source_id = text(item.get("id"))
    title = text(item.get("title"))
    url = text(item.get("jobUrl"))
    if not source_id or not title or not url:
        return None
    mode = MODES.get(text(item.get("workplaceType")).lower())
    entries = [item, *(item.get("secondaryLocations") or [])]
    places = [p for e in entries if (p := _place(e, mode))]
    names = [text(e.get("location")) for e in entries if isinstance(e, dict) and e.get("location")]
    comp = obj(item.get("compensation"))
    return Job(
        site="ashby",
        job_id=make_id("ab", source_id),
        title=title,
        job_url=url,
        apply_links=[text(item.get("applyUrl")) or url, url],
        company=company or board,
        location=" / ".join(dict.fromkeys(names)),
        places=places,
        work_mode=mode,
        posted_at=utc_date(item.get("publishedAt")),
        salary=text(comp.get("compensationTierSummary")),
        description_html=text(item.get("descriptionHtml")),
    )
