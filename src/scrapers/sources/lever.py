"""Lever company job boards (architecture/sites/lever.md).

One public call per company. The response has no company name, so the
`source.boards` list may map each board to its name. Board names are
case-sensitive on Lever.
"""

from __future__ import annotations

from typing import Any

from scrapers.core.ids import make_id
from scrapers.core.job import Job
from scrapers.core.location import Place, classify, country_code
from scrapers.http import Http
from scrapers.sources.base import FetchResult, board_list, obj, text, utc_date
from scrapers.sources.greenhouse import fetch_boards

URL = "https://api.lever.co/v0/postings/{board}"
MODES = {"remote": "remote", "hybrid": "hybrid", "on-site": "onsite"}


class Lever:
    name = "lever"
    option_keys = frozenset({"boards", "max_boards"})
    used_fields = frozenset(
        {"id", "text", "hostedUrl", "applyUrl", "createdAt", "workplaceType", "country"}
        | {"categories", "salaryRange", "description", "lists", "additional"}
    )
    known_fields = frozenset(
        {"additionalPlain", "descriptionBody", "descriptionBodyPlain", "descriptionPlain"}
        | {"opening", "openingPlain", "salaryDescription", "salaryDescriptionPlain"}
    )

    def fetch(self, http: Http, options: dict[str, Any]) -> FetchResult:
        return fetch_boards(self.name, http, board_list(options), self._board)

    def _board(self, http: Http, board: str, company: str, result: FetchResult) -> None:
        data = http.get_json(URL.format(board=board), {"mode": "json"})
        for item in data if isinstance(data, list) else []:
            if isinstance(item, dict) and (job := parse(item, board, company)):
                result.saw(item, "createdAt")
                result.jobs.append(job)


def _salary(r: Any) -> str:
    if not isinstance(r, dict) or not (r.get("min") or r.get("max")):
        return ""
    lo, hi = r.get("min") or 0, r.get("max") or 0
    span = f"{lo:,}–{hi:,}" if lo and hi and lo != hi else f"{lo or hi:,}"
    interval = text(r.get("interval")).removesuffix("-salary").replace("-", " ")
    tail = " ".join(x for x in (text(r.get("currency")), interval) if x)
    return f"{span} {tail}".strip()


def parse(item: dict[str, Any], board: str, company: str) -> Job | None:
    source_id = text(item.get("id"))
    title = text(item.get("text"))
    url = text(item.get("hostedUrl"))
    if not source_id or not title or not url:
        return None
    cats = obj(item.get("categories"))
    locations = [x for x in cats.get("allLocations") or [] if isinstance(x, str)]
    location = " / ".join(locations) or text(cats.get("location"))
    mode = MODES.get(text(item.get("workplaceType")).lower())
    code = country_code(text(item.get("country")))
    place = classify(location)
    countries = frozenset({code}) if code else place.countries
    lists = " ".join(
        f"{text(x.get('text'))} {text(x.get('content'))}"
        for x in item.get("lists") or []
        if isinstance(x, dict)
    )
    return Job(
        site="lever",
        job_id=make_id("lv", source_id),
        title=title,
        job_url=url,
        apply_links=[text(item.get("applyUrl")) or url, url],
        company=company or board,
        location=location,
        places=[Place(mode or place.work_mode, countries, place.worldwide)],
        work_mode=mode,
        posted_at=utc_date(item.get("createdAt")),
        salary=_salary(item.get("salaryRange")),
        description_html=f"{text(item.get('description'))} {lists} {text(item.get('additional'))}",
    )
