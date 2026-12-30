"""Jobicy's public API (architecture/sites/jobicy.md).

Poll at most hourly. The feed covers the last 7 days, so every page is read.
"""

from __future__ import annotations

from typing import Any

from scrapers.core.ids import make_id
from scrapers.core.job import Job
from scrapers.http import Http
from scrapers.sources.base import FetchResult, places_from_names, text, utc_date
from scrapers.sources.remotefirstjobs import page_company_site

URL = "https://jobicy.com/api/jobs"
DEFAULT_GEO = "usa"
DEFAULT_INDUSTRY = "engineering"
DEFAULT_MAX_PAGES = 5
PAGE_SIZE = "100"


class Jobicy:
    name = "jobicy"
    option_keys = frozenset({"geo", "industry", "max_pages"})
    used_fields = frozenset(
        {"id", "url", "jobTitle", "companyName", "jobGeo", "pubDate", "jobDescription"}
        | {"salaryMin", "salaryMax", "salaryCurrency", "salaryPeriod"}
    )
    known_fields = frozenset(
        {"companyLogo", "companySlug", "expiryDate", "jobExcerpt", "jobIndustry", "jobLevel"}
        | {"jobLevelSlugs", "jobSlug", "jobType", "jobTypeSlugs"}
    )

    def fetch(self, http: Http, options: dict[str, Any]) -> FetchResult:
        params = {
            "count": PAGE_SIZE,
            "geo": str(options.get("geo", DEFAULT_GEO)),
            "industry": str(options.get("industry", DEFAULT_INDUSTRY)),
        }
        max_pages = int(options.get("max_pages", DEFAULT_MAX_PAGES))
        result = FetchResult()
        for _page in range(max_pages):
            data = http.get_json(URL, params)
            items = data.get("jobs") if isinstance(data, dict) else None
            if not isinstance(items, list):
                raise ValueError("unexpected response: no jobs list")
            for item in items:
                if isinstance(item, dict) and (job := parse(item)):
                    result.jobs.append(job)
                    result.saw(item, "pubDate")
            cursor = data.get("nextCursor")
            if not data.get("hasMore") or not cursor:
                result.complete = True  # the whole 7-day feed was read
                break
            params["cursor"] = str(cursor)
        else:
            result.notes.append("cap hit")
        return result

    def company_site(self, http: Http, job: Job) -> str:
        return page_company_site(http, job)


def _salary(item: dict[str, Any]) -> str:
    lo, hi = (
        v if isinstance(v, int | float) else 0
        for v in (item.get("salaryMin"), item.get("salaryMax"))
    )
    if not lo and not hi:
        return ""
    span = f"{lo:,}–{hi:,}" if lo and hi and lo != hi else f"{lo or hi:,}"
    tail = " ".join(text(item.get(k)) for k in ("salaryCurrency", "salaryPeriod") if item.get(k))
    return f"{span} {tail}".strip()


def parse(item: dict[str, Any]) -> Job | None:
    source_id = str(item.get("id") or "").strip()
    title = text(item.get("jobTitle"))
    url = text(item.get("url"))
    if not source_id or not title or not url:
        return None
    geo = text(item.get("jobGeo"))
    names = [g.strip() for g in geo.split(",") if g.strip()]
    return Job(
        site="jobicy",
        job_id=make_id("jcy", source_id),
        title=title,
        job_url=url,
        apply_links=[url],
        company=text(item.get("companyName")),
        location=", ".join(names) or "Remote",
        places=places_from_names(names, "remote"),
        work_mode="remote",
        posted_at=utc_date(item.get("pubDate")),
        salary=_salary(item),
        description_html=text(item.get("jobDescription")),
    )
