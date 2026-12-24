"""Remotely's public API (architecture/sites/remotely.md): newest jobs first, every kind."""

from __future__ import annotations

from typing import Any

from scrapers.core.ids import make_id
from scrapers.core.job import Job
from scrapers.http import Http
from scrapers.sources.base import FetchResult, places_from_names, text, utc_date

URL = "https://tryremotely.com/api/v1/job-listings"
PAGE_SIZE = 100
MAX_PAGES = 10
_MODES = {"remote": "remote", "hybrid": "hybrid", "on site": "onsite"}


class Remotely:
    name = "remotely"
    option_keys = frozenset({"max_pages"})
    used_fields = frozenset(
        {"slug", "title", "companyName", "workModel", "locations", "description"}
        | {"minSalary", "maxSalary", "currency", "pubDate", "guid"}
    )
    known_fields = frozenset(
        {"mainCategory", "companyLogo", "jobType", "seniorityLevel", "tags"}
        | {"expiryDate", "applicationLink"}
    )

    def fetch(self, http: Http, options: dict[str, Any]) -> FetchResult:
        result = FetchResult()
        seen: set[str] = set()
        for page in range(int(options.get("max_pages", MAX_PAGES))):
            params = {"offset": str(page * PAGE_SIZE), "limit": str(PAGE_SIZE)}
            data = http.get_json(URL, params)
            items = data.get("jobs") if isinstance(data, dict) else None
            if not isinstance(items, list):
                raise ValueError("unexpected response: no jobs list")
            for item in items:
                if not isinstance(item, dict):
                    continue
                result.saw(item, "pubDate")
                job = parse(item)
                # Jobs added while we page push older ones onto the next page again.
                if job and job.job_id not in seen:
                    seen.add(job.job_id)
                    result.jobs.append(job)
            if len(items) < PAGE_SIZE:
                result.complete = True
                break
        return result


def parse(item: dict[str, Any]) -> Job | None:
    slug, title, url = (text(item.get(k)) for k in ("slug", "title", "guid"))
    if not slug or not title or not url:
        return None
    mode = _MODES.get(text(item.get("workModel")).lower())
    names = [n.strip() for n in item.get("locations") or [] if isinstance(n, str) and n.strip()]
    return Job(
        site="remotely",
        job_id=make_id("rly", slug),
        title=title,
        job_url=url,
        apply_links=[url],
        company=text(item.get("companyName")),
        location="; ".join(names),
        places=places_from_names(names, mode),
        work_mode=mode,
        posted_at=utc_date(item.get("pubDate")),  # Unix seconds
        salary=_salary(item),
        description_html=text(item.get("description")),
    )


def _salary(item: dict[str, Any]) -> str:
    low, high = (
        v if isinstance(v, int | float) else 0
        for v in (item.get("minSalary"), item.get("maxSalary"))
    )
    if not low and not high:
        return ""
    span = f"{low:,.0f}–{high:,.0f}" if low and high and low != high else f"{high or low:,.0f}"
    return f"{span} {text(item.get('currency'))}".strip()
