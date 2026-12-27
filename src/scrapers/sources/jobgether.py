"""Jobgether's documented public jobs API (architecture/sites/jobgether.md).

No key. POST with a JSON body, as the docs offer. `/api/v1/jobs` is the same
API but answers programs with a bot check; the docs list this address beside it.
"""

from __future__ import annotations

import re
from typing import Any

from scrapers.core.ids import make_id
from scrapers.core.job import Job
from scrapers.core.location import Place, classify
from scrapers.http import Http
from scrapers.sources.base import FetchResult, text, utc_date

URL = "https://jobgether.com/astroapi/ai/jobs.json"
DEFAULT_MAX_PAGES = 3
MAX_PAGES = 10  # the API's own limit
PAGE_SIZE = 25  # the API's maximum
DEFAULT_LOCATIONS = ("united-states",)
_MODES = {"full remote": "remote", "remote first": "remote", "hybrid": "hybrid"}
_SALARY = re.compile(r"^(\d+)-(\d+) ([A-Z]{3})$")


class Jobgether:
    name = "jobgether"
    option_keys = frozenset({"queries", "max_pages", "locations"})
    used_fields = frozenset(
        {"id", "title", "company", "url", "location", "remote", "salaryRange", "postedAt"}
    )
    known_fields = frozenset({"contractType", "experience", "jobFunctions", "matchedOn"})

    def fetch(self, http: Http, options: dict[str, Any]) -> FetchResult:
        max_pages = min(int(options.get("max_pages", DEFAULT_MAX_PAGES)), MAX_PAGES)
        locations = list(options.get("locations") or DEFAULT_LOCATIONS)
        result = FetchResult()
        seen: set[str] = set()
        for query in options.get("queries") or []:
            titles: list[str] = []
            for page in range(1, max_pages + 1):
                body = {
                    "keyword": str(query),
                    "locations": locations,
                    "remoteType": "full-remote",
                    "sort": "date",
                    "limit": PAGE_SIZE,
                    "page": page,
                }
                data = http.post_json(URL, body)
                items = data.get("jobs") if isinstance(data, dict) else None
                if not isinstance(items, list):
                    raise ValueError("unexpected response: no jobs list")
                for item in items:
                    job = parse(item) if isinstance(item, dict) else None
                    if job:
                        titles.append(job.title)
                    if job and job.job_id not in seen:
                        seen.add(job.job_id)
                        result.saw(item, "postedAt")
                        result.jobs.append(job)
                if not (data.get("pagination") or {}).get("hasMore"):
                    break
            result.searched[query] = titles
        return result


def _salary(value: object) -> str:
    m = _SALARY.match(text(value))
    if not m:
        return text(value)
    lo, hi, currency = int(m[1]), int(m[2]), m[3]
    span = f"{lo:,}–{hi:,}" if lo != hi else f"{lo:,}"
    return f"{span} {currency} yearly"


def parse(item: dict[str, Any]) -> Job | None:
    source_id = text(item.get("id"))
    title = text(item.get("title"))
    url = text(item.get("url"))
    if not source_id or not title or not url:
        return None
    location = text(item.get("location"))
    mode = _MODES.get(text(item.get("remote")).lower())
    place = classify(location)
    return Job(
        site="jobgether",
        job_id=make_id("jg", source_id),
        title=title,
        job_url=url,  # Jobgether's own page: the API gives no company apply link
        apply_links=[url],
        company=text(item.get("company")),
        location=location,
        places=[Place(mode or place.work_mode, place.countries, place.worldwide)],
        work_mode=mode,
        posted_at=utc_date(item.get("postedAt")),
        salary=_salary(item.get("salaryRange")),
    )
