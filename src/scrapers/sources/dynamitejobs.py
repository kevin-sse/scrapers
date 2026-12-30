"""Dynamite Jobs' remote development category page (architecture/sites/dynamitejobs.md).

The page embeds 20 jobs as a JSON string in `window.__PINIA_STATE__`: featured
jobs first, then the newest, about 2 days. Every job is remote; the country
codes in `locationSlugs` say where it may be done from.
"""

from __future__ import annotations

import json
import re
from typing import Any

from scrapers.core.ids import make_id
from scrapers.core.job import Job
from scrapers.core.location import Place
from scrapers.http import Http
from scrapers.sources.base import (
    FetchResult,
    obj,
    places_from_names,
    text,
    utc_date,
    utc_datetime,
)

URL = "https://dynamitejobs.com/category/remote-development-jobs"
JOB_PAGE = "https://dynamitejobs.com/company/{company}/remote-job/{slug}"
_STATE = re.compile(r'window\.__PINIA_STATE__\s*=\s*("(?:[^"\\]|\\.)*")')
# Region slugs the site uses besides country codes.
_REGIONS = {
    "latinamerica": "Latin America",
    "europe": "Europe",
    "apac": "APAC",
    "southamerica": "South America",
}


class DynamiteJobs:
    name = "dynamitejobs"
    option_keys = frozenset({"url"})
    used_fields = frozenset(
        {"id", "slug", "title", "company", "locationSlugs", "publishedAt", "salary", "flags"}
    )
    known_fields = frozenset(
        {"coupons", "createdVia", "expiresAt", "paid", "publishedByUid", "publishedByVia"}
        | {"shortDescription", "skills", "source", "status", "type", "updatedAt"}
    )

    def fetch(self, http: Http, options: dict[str, Any]) -> FetchResult:
        result = FetchResult()
        items = jobs(http.get_text(str(options.get("url", URL))))
        for item in items:
            result.saw(item, "")
            if job := parse(item):
                result.jobs.append(job)
        # Pinned jobs (featured, promoted, employer-posted) sit on top at any age; the
        # newest-first list after them ends with the oldest regular job.
        if items:
            result.oldest_posted = utc_datetime(items[-1].get("publishedAt"))
        return result


def jobs(page_html: str) -> list[dict[str, Any]]:
    m = _STATE.search(page_html)
    if not m:
        raise ValueError("page changed: no __PINIA_STATE__")
    try:
        state = json.loads(json.loads(m.group(1)))
        found = state["categoryJobs"]["jobs"]
    except (KeyError, TypeError, json.JSONDecodeError) as e:
        raise ValueError(f"page changed: no categoryJobs ({e})") from e
    if not isinstance(found, list):
        raise ValueError("page changed: categoryJobs.jobs is not a list")
    return [j for j in found if isinstance(j, dict)]


def parse(item: dict[str, Any]) -> Job | None:
    source_id, title, slug = text(item.get("id")), text(item.get("title")), text(item.get("slug"))
    company = obj(item.get("company"))
    handle = text(company.get("usernameLow")) or text(company.get("username")).lower()
    flags = obj(item.get("flags"))
    if not source_id or not title or not slug or not handle or flags.get("isDeleted") is True:
        return None
    names = [_REGIONS.get(s, s) for s in item.get("locationSlugs") or [] if isinstance(s, str)]
    url = JOB_PAGE.format(company=handle, slug=slug)
    return Job(
        site="dynamitejobs",
        job_id=make_id("dyn", source_id),
        title=title,
        job_url=url,  # the list has no direct apply link
        apply_links=[url],
        company=text(company.get("name")),
        company_url=text(company.get("companyUrl")),
        location="; ".join(names),
        places=_places(names),
        work_mode="remote",
        posted_at=utc_date(item.get("publishedAt")),  # Unix ms
        salary=_salary(obj(item.get("salary"))),
    )


def _salary(salary: dict[str, Any]) -> str:
    low, high = salary.get("from"), salary.get("to")
    if salary.get("public") is not True or not isinstance(high, int | float) or high <= 0:
        return ""
    fmt = ",.2f" if isinstance(low, float) or isinstance(high, float) else ",.0f"
    low_ok = isinstance(low, int | float) and low and low != high
    span = f"{low:{fmt}}–{high:{fmt}}" if low_ok else f"{high:{fmt}}"
    kind = text(salary.get("type"))
    return f"{span} {text(salary.get('currency')) or 'USD'}" + (f" {kind}" if kind else "")


def _places(names: list[str]) -> list[Place]:
    """ISO country codes as given ("US"); region names through the shared lookup."""
    codes = frozenset(n.upper() for n in names if len(n) == 2 and n.isalpha())
    out = [Place("remote", codes)] if codes else []
    rest = [n for n in names if n.upper() not in codes]
    return out + places_from_names(rest, "remote")
