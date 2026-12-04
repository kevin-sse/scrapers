"""Remotive's public API (architecture/sites/remotive.md).

Terms: link back and name Remotive; jobs are delayed 24 hours; at most ~4
calls a day (hence `min_interval_hours` on this site). The free feed currently
returns ~16 jobs from all categories, so the title filter does the work.
"""

from __future__ import annotations

from typing import Any

from scrapers.core.ids import make_id
from scrapers.core.job import Job
from scrapers.core.location import classify
from scrapers.http import Http
from scrapers.sources.base import FetchResult, text, utc_date

URL = "https://remotive.com/api/remote-jobs"
DEFAULT_CATEGORY = "software-development"


class Remotive:
    name = "remotive"
    option_keys = frozenset({"category"})
    used_fields = frozenset(
        {"id", "title", "url", "company_name", "candidate_required_location"}
        | {"publication_date", "salary", "description"}
    )
    known_fields = frozenset({"category", "company_logo", "company_logo_url", "job_type", "tags"})

    def fetch(self, http: Http, options: dict[str, Any]) -> FetchResult:
        category = str(options.get("category", DEFAULT_CATEGORY))
        data = http.get_json(URL, {"category": category})
        items = data.get("jobs") if isinstance(data, dict) else None
        if not isinstance(items, list):
            raise ValueError("unexpected response: no jobs list")
        result = FetchResult()
        for item in items:
            if isinstance(item, dict) and (job := parse(item)):
                result.jobs.append(job)
                result.saw(item, "publication_date")
        return result


def parse(item: dict[str, Any]) -> Job | None:
    source_id = text(str(item.get("id") or ""))
    title = text(item.get("title"))
    url = text(item.get("url"))
    if not source_id or not title or not url:
        return None
    location = text(item.get("candidate_required_location")) or "Remote"
    return Job(
        site="remotive",
        job_id=make_id("rmt", source_id),
        title=title,
        job_url=url,
        apply_links=[url],
        company=text(item.get("company_name")),
        location=location,
        places=[classify(location)],
        work_mode="remote",
        posted_at=utc_date(item.get("publication_date")),
        salary=text(item.get("salary")),
        description_html=text(item.get("description")),
    )
