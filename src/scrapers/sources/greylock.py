"""Greylock's portfolio jobs page (architecture/sites/greylock.md).

The page embeds its 60 newest jobs across all roles (about 6 days) and
ignores URL filters, so remote jobs are picked here and titles by the rules.
"""

from __future__ import annotations

from datetime import date
from typing import Any

from scrapers.core.ids import make_id
from scrapers.core.job import Job
from scrapers.core.location import classify
from scrapers.core.urls import clean
from scrapers.http import Http
from scrapers.sources import nextflight
from scrapers.sources.base import FetchResult, places_from_names, text, utc_date

URL = "https://greylock.com/jobs/portfolio-jobs/"


class Greylock:
    name = "greylock"
    option_keys = frozenset({"url"})
    used_fields = frozenset(
        {"id", "title", "companyName", "companyDomain", "applyUrl", "createdAt"}
        | {"locations", "normalizedLocations", "workMode", "salary"}
    )
    known_fields = frozenset(
        {"logoUrl", "functions", "seniorities", "skills", "salaryUsdYear"}
        | {"isIntern", "stage", "markets", "hasDescription"}
    )

    def fetch(self, http: Http, options: dict[str, Any]) -> FetchResult:
        data = nextflight.payload(http.get_text(str(options.get("url", URL))))
        jobs = nextflight.object_at(data, '{"jobs":[').get("jobs")
        if not isinstance(jobs, list):
            raise ValueError("page changed: no jobs list")
        result = FetchResult()
        for item in jobs:
            if not isinstance(item, dict):
                continue
            result.saw(item, "createdAt")
            if job := parse(item):
                result.jobs.append(job)
        return result


def parse(item: dict[str, Any]) -> Job | None:
    source_id = text(item.get("id"))
    title = text(item.get("title"))
    url = clean(text(item.get("applyUrl"))) or ""
    names = [text(n) for n in item.get("normalizedLocations") or [] if text(n)]
    shown = [text(n) for n in item.get("locations") or [] if text(n)]
    mode = item.get("workMode")
    if mode == "unknown" and classify("; ".join(shown)).work_mode == "remote":
        mode = "remote"  # "unknown" jobs whose location text says remote
    if not source_id or not title or not url or mode != "remote":
        return None
    salary = item.get("salary")
    domain = text(item.get("companyDomain"))
    return Job(
        site="greylock",
        job_id=make_id("gl", source_id[:24]),
        title=title,
        job_url=url,  # the company's own posting
        apply_links=[url],
        company=text(item.get("companyName")),
        company_url=f"https://{domain}/" if domain else "",
        location="; ".join(shown or names),
        places=places_from_names(names or shown, "remote"),
        work_mode="remote",
        posted_at=_day(item.get("createdAt")),
        salary=salary if isinstance(salary, str) else "",
    )


def _day(value: object) -> date | None:
    """A midnight-UTC createdAt is a bare date; keep it rather than shift it to Central."""
    raw = text(value)
    if raw.endswith("T00:00:00Z"):
        try:
            return date.fromisoformat(raw[:10])
        except ValueError:
            return None
    return utc_date(raw)
