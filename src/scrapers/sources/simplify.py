"""Simplify's curated US-remote software jobs list (architecture/sites/simplify.md).

The list page embeds its 30 most recently updated jobs as page data, with no
paging.
"""

from __future__ import annotations

import json
import re
from datetime import UTC, date, datetime
from typing import Any

from scrapers.core.ids import make_id
from scrapers.core.job import Job
from scrapers.core.location import Place
from scrapers.http import Http
from scrapers.sources.base import FetchResult, text, utc_date
from scrapers.sources.remotefirstjobs import page_company_site

URL = "https://simplify.jobs/l/List-Remote-Software-Engineering-Jobs-2026"
JOB_PAGE = "https://simplify.jobs/p/{id}"
US_REMOTE = "remote:country:US"
_NEXT_DATA = re.compile(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', re.S)
DAY_S = 86_400
_YEARLY = 4  # salary_period seen with yearly amounts such as 200000-260000


class Simplify:
    name = "simplify"
    option_keys = frozenset({"url"})
    used_fields = frozenset(
        {"id", "title", "company_name", "locations", "location_eligibility_tokens"}
        | {"min_salary", "max_salary", "salary_period", "currency_type", "start_date"}
        | {"updated_date"}
    )
    known_fields = frozenset(
        {"company_id", "company_logo", "company_size", "end_date", "experience_level"}
        | {"functions", "funding_stage", "funding_total", "hybrid_geolocations"}
        | {"hybrid_locations", "in_person_geolocations", "in_person_locations"}
        | {"is_autopilot_supported", "is_scout_job_posting", "location_arrangements"}
        | {"location_eligibility_version", "majors", "objectID", "physical_countries"}
        | {"posting_id", "promoted_rank", "remote_locations", "seasons", "shuffle_key"}
        | {"sponsors_h1b", "travel_requirements", "type", "year_founded"}
    )

    def fetch(self, http: Http, options: dict[str, Any]) -> FetchResult:
        result = FetchResult()
        for item in hits(http.get_text(str(options.get("url", URL)))):
            result.saw(item, "updated_date")  # the list is ordered by update time
            if job := parse(item):
                result.jobs.append(job)
        return result

    def company_site(self, http: Http, job: Job) -> str:
        return page_company_site(http, job)


def hits(page_html: str) -> list[dict[str, Any]]:
    """The page's job hits; ValueError when the page no longer carries them."""
    m = _NEXT_DATA.search(page_html)
    if not m:
        raise ValueError("page changed: no __NEXT_DATA__ script")
    try:
        data = json.loads(m.group(1))["props"]["pageProps"]["initialJobHits"]
    except (KeyError, TypeError, json.JSONDecodeError) as e:
        raise ValueError(f"page changed: no initialJobHits ({e})") from e
    if not isinstance(data, list):
        raise ValueError("page changed: initialJobHits is not a list")
    return [h for h in data if isinstance(h, dict)]


def parse(item: dict[str, Any]) -> Job | None:
    source_id = text(item.get("id"))
    title = text(item.get("title"))
    if not source_id or not title:
        return None
    if US_REMOTE not in (item.get("location_eligibility_tokens") or []):
        return None  # office-only listings appear in the remote list too
    names = [text(n) for n in item.get("locations") or [] if text(n)]
    url = JOB_PAGE.format(id=source_id)
    return Job(
        site="simplify",
        job_id=make_id("sim", source_id),
        title=title,
        job_url=url,
        apply_links=[url],
        company=text(item.get("company_name")),
        location="; ".join(names),
        places=[Place("remote", frozenset({"US"}))],
        work_mode="remote",
        posted_at=_posted(item.get("start_date")),
        salary=_salary(item),
    )


def _posted(value: object) -> date | None:
    """A midnight-UTC start_date is a bare date; converting it to Central would lose a day."""
    if isinstance(value, int) and value > 0 and value % DAY_S == 0:
        return datetime.fromtimestamp(value, UTC).date()
    return utc_date(value)


def _salary(item: dict[str, Any]) -> str:
    low, high = item.get("min_salary"), item.get("max_salary")
    if not isinstance(low, int | float) or not isinstance(high, int | float) or high <= 0:
        return ""
    span = f"{low:,.0f}–{high:,.0f}" if low and low != high else f"{high:,.0f}"
    period_code = item.get("salary_period")
    if period_code not in (None, _YEARLY):
        return ""  # an unmapped period would print a bare number
    period = " yearly" if period_code == _YEARLY else ""
    return f"{span} {text(item.get('currency_type')) or 'USD'}{period}"
