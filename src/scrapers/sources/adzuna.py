"""Adzuna's search API, with a free key (architecture/sites/adzuna.md).

The one site that needs an API key: `ADZUNA_APP_ID` and `ADZUNA_APP_KEY` come from
the environment (GitHub secrets), never from the sheet. Each listing
is credited as Adzuna (its `job_site`).
"""

from __future__ import annotations

import os
import re
from collections.abc import Mapping
from typing import Any

from scrapers.core.ids import make_id
from scrapers.core.job import Job
from scrapers.core.location import Place
from scrapers.http import Http
from scrapers.sources.base import FetchResult, obj, text, utc_date

URL = "https://api.adzuna.com/v1/api/jobs/us/search/{page}"
DEFAULT_MAX_PAGES = 2
DEFAULT_MAX_DAYS = 7
PAGE_SIZE = 50
_TAG = re.compile(r"<[^>]+>")
_REMOTE = re.compile(r"\bremote\b", re.I)
_HYBRID = re.compile(r"\bhybrid\b", re.I)


class Adzuna:
    name = "adzuna"
    option_keys = frozenset({"queries", "max_pages", "max_days_old"})
    used_fields = frozenset(
        {"id", "title", "company", "location", "description", "redirect_url", "created"}
        | {"salary_min", "salary_max", "salary_is_predicted"}
    )
    known_fields = frozenset(
        {"__CLASS__", "adref", "category", "contract_time", "contract_type"}
        | {"latitude", "longitude"}
    )

    def __init__(self, env: Mapping[str, str] = os.environ) -> None:
        self._env = env

    def fetch(self, http: Http, options: dict[str, Any]) -> FetchResult:
        app_id = self._env.get("ADZUNA_APP_ID", "").strip()
        app_key = self._env.get("ADZUNA_APP_KEY", "").strip()
        if not app_id or not app_key:
            raise ValueError("ADZUNA_APP_ID and ADZUNA_APP_KEY are not set")
        max_pages = int(options.get("max_pages", DEFAULT_MAX_PAGES))
        result = FetchResult()
        seen: set[str] = set()
        for query in options.get("queries") or []:
            titles: list[str] = []
            for page in range(1, max_pages + 1):
                params = {
                    "app_id": app_id,
                    "app_key": app_key,
                    "results_per_page": str(PAGE_SIZE),
                    "title_only": str(query),
                    "what_and": "remote",
                    "max_days_old": str(options.get("max_days_old", DEFAULT_MAX_DAYS)),
                    "sort_by": "date",
                    "content-type": "application/json",
                }
                data = http.get_json(URL.format(page=page), params)
                items = data.get("results") if isinstance(data, dict) else None
                if not isinstance(items, list):
                    raise ValueError("unexpected response: no results list")
                for item in items:
                    job = parse(item) if isinstance(item, dict) else None
                    if job:
                        titles.append(job.title)
                    if job and job.job_id not in seen:
                        seen.add(job.job_id)
                        result.saw(item, "created")
                        result.jobs.append(job)
                if len(items) < PAGE_SIZE:
                    break
            result.searched[query] = titles
        return result


def _clean(value: object) -> str:
    return " ".join(_TAG.sub(" ", text(value)).split())


def _salary(item: dict[str, Any]) -> str:
    if str(item.get("salary_is_predicted")) == "1":
        return ""  # Adzuna's own estimate, not the employer's
    lo, hi = (
        v if isinstance(v, int | float) else 0
        for v in (item.get("salary_min"), item.get("salary_max"))
    )
    if not lo and not hi:
        return ""
    span = f"{lo:,.0f}–{hi:,.0f}" if lo and hi and lo != hi else f"{lo or hi:,.0f}"
    return f"{span} USD yearly"


def parse(item: dict[str, Any]) -> Job | None:
    source_id = str(item.get("id") or "").strip()
    title = _clean(item.get("title"))
    url = text(item.get("redirect_url"))
    if not source_id or not title or not url:
        return None
    snippet = _clean(item.get("description"))
    words = f"{title} {snippet}"
    # The search asked for "remote"; a hybrid mention or none at all leaves it to the place.
    mode = "hybrid" if _HYBRID.search(words) else "remote" if _REMOTE.search(words) else None
    location = _clean(obj(item.get("location")).get("display_name")) or "US"
    return Job(
        site="adzuna",
        job_id=make_id("adz", source_id),
        title=title,
        job_url=url,
        apply_links=[url],
        company=_clean(obj(item.get("company")).get("display_name")),
        location=location,
        places=[Place(mode, frozenset({"US"}))],  # the /us/ search returns US jobs only
        work_mode=mode,
        posted_at=utc_date(item.get("created")),
        salary=_salary(item),
        description_html=snippet,
    )
