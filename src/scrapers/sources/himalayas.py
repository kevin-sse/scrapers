"""Himalayas' public search API (architecture/sites/himalayas.md).

Search returns 20 jobs a page, newest first with `sort=recent`; each phrase of
`title_include` is searched up to `max_pages` pages.
"""

from __future__ import annotations

from typing import Any

from scrapers.core.ids import url_id
from scrapers.core.job import Job
from scrapers.core.location import Place
from scrapers.http import Http
from scrapers.sources.base import FetchResult, places_from_names, text, utc_date

URL = "https://himalayas.app/jobs/api/search"
DEFAULT_MAX_PAGES = 3


class Himalayas:
    name = "himalayas"
    option_keys = frozenset({"queries", "max_pages"})
    used_fields = frozenset(
        {"guid", "title", "companyName", "locationRestrictions", "pubDate", "description"}
        | {"minSalary", "maxSalary", "currency", "salaryPeriod"}
    )
    known_fields = frozenset(
        {"applicationLink", "categories", "companyLogo", "companySlug", "employmentType"}
        | {"excerpt", "expiryDate", "parentCategories", "seniority", "timezoneRestrictions"}
    )

    def fetch(self, http: Http, options: dict[str, Any]) -> FetchResult:
        queries = options.get("queries") or ["software engineer"]
        max_pages = int(options.get("max_pages", DEFAULT_MAX_PAGES))
        result = FetchResult()
        seen: set[str] = set()
        pages = 0
        for query in queries:
            titles: list[str] = []
            for page in range(1, max_pages + 1):
                params = {"q": query, "country": "US", "sort": "recent", "page": str(page)}
                data = http.get_json(URL, params)
                pages += 1
                items = data.get("jobs") if isinstance(data, dict) else None
                if not items:
                    break  # an empty page ends the search; totalCount is unreliable
                for item in items:
                    job = parse(item) if isinstance(item, dict) else None
                    if job:
                        titles.append(job.title)
                        result.saw(item, "pubDate")
                        if job.job_id not in seen:
                            seen.add(job.job_id)
                            result.jobs.append(job)
                if page == max_pages:
                    result.notes.append(f"cap hit: {query!r}")
            result.searched[query] = titles
        result.notes.insert(0, f"pages {pages}")
        return result


def _salary(item: dict[str, Any]) -> str:
    lo, hi = item.get("minSalary"), item.get("maxSalary")
    if not lo and not hi:
        return ""

    def k(n: Any) -> str:
        return f"{n / 1000:g}k" if isinstance(n, int | float) and n >= 1000 else str(n or "")

    span = f"{k(lo)}–{k(hi)}" if lo and hi and lo != hi else k(lo or hi)
    return " ".join(
        x for x in (span, text(item.get("currency")), text(item.get("salaryPeriod"))) if x
    )


def parse(item: dict[str, Any]) -> Job | None:
    guid = text(item.get("guid"))
    title = text(item.get("title"))
    if not guid or not title:
        return None
    names = [n for n in item.get("locationRestrictions") or [] if isinstance(n, str)]
    places = places_from_names(names, "remote") or [Place("remote", frozenset(), worldwide=True)]
    return Job(
        site="himalayas",
        job_id=url_id("him", guid),
        title=title,
        job_url=guid,
        apply_links=[guid],
        company=text(item.get("companyName")),
        location=", ".join(names) or "Worldwide",
        places=places,
        work_mode="remote",
        posted_at=utc_date(item.get("pubDate")),
        salary=_salary(item),
        description_html=text(item.get("description")),
    )
