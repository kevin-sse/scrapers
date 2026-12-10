"""4 Day Week's documented public jobs API (architecture/sites/fourdayweek.md).

One call returns the newest 100 remote US engineering jobs, about a week's
worth. The site's terms ban scraping but exempt this documented API.
"""

from __future__ import annotations

from typing import Any

from scrapers.core.ids import make_id
from scrapers.core.job import Job
from scrapers.core.location import Place
from scrapers.http import Http
from scrapers.sources.base import FetchResult, obj, text, utc_date

URL = "https://4dayweek.io/api/v2/jobs"
PARAMS = {
    "category": "engineering",
    "work_arrangement": "remote",
    "country": "United States",
    "limit": "100",
}
US = "United States"
CENTS = 100
PERIODS = {"year": "yearly", "month": "monthly", "week": "weekly", "day": "daily", "hour": "hourly"}


class FourDayWeek:
    name = "fourdayweek"
    option_keys = frozenset({"category"})
    used_fields = frozenset(
        {"id", "title", "description", "url", "locations"}
        | {"salary_min", "salary_max", "salary_currency", "salary_period", "posted_at"}
        | {"company"}
    )
    known_fields = frozenset(
        {
            "work_arrangement",
            "slug",
            "category",
            "role",
            "level",
            "schedule_type",
            "hours_per_week_min",
        }
        | {"hours_per_week_max", "skills", "stack", "tools", "contract_type", "timezones"}
    )

    def fetch(self, http: Http, options: dict[str, Any]) -> FetchResult:
        params = PARAMS | {"category": str(options.get("category", PARAMS["category"]))}
        data = obj(http.get_json(URL, params))
        items = data.get("data")
        if not isinstance(items, list):
            raise ValueError("API changed: no data list")
        result = FetchResult()
        result.notes.append(f"total {data.get('total')}")
        for item in items:
            if not isinstance(item, dict):
                continue
            result.saw(item, "posted_at")
            if job := parse(item):
                result.jobs.append(job)
        return result


def parse(item: dict[str, Any]) -> Job | None:
    source_id = text(item.get("id"))
    title = text(item.get("title"))
    url = text(item.get("url"))
    if not source_id or not title or not url:
        return None
    locations = [obj(loc) for loc in item.get("locations") or []]
    us_remote = any(
        text(loc.get("country")) == US and text(loc.get("work_arrangement")) == "remote"
        for loc in locations
    )
    if not us_remote:  # the API filters this already; recheck in case it stops
        return None
    company = obj(item.get("company"))
    return Job(
        site="fourdayweek",
        job_id=make_id("4dw", source_id),
        title=title,
        job_url=url,  # the API gives no apply link
        apply_links=[url],
        company=text(company.get("name")),
        company_url=text(company.get("website")),
        location="; ".join(
            dict.fromkeys(text(loc.get("country")) for loc in locations if loc.get("country"))
        ),
        places=[Place("remote", frozenset({"US"}))],
        work_mode="remote",
        posted_at=utc_date(item.get("posted_at")),
        salary=_salary(item),
        description_html=text(item.get("description")),
    )


def _salary(item: dict[str, Any]) -> str:
    low, high = item.get("salary_min"), item.get("salary_max")
    if not isinstance(high, int | float) or high <= 0:
        return ""
    low_d = low / CENTS if isinstance(low, int | float) and low > 0 else 0
    high_d = high / CENTS
    period = text(item.get("salary_period"))
    fmt = ",.2f" if period == "hour" else ",.0f"
    span = f"{low_d:{fmt}}–{high_d:{fmt}}" if low_d and low_d != high_d else f"{high_d:{fmt}}"
    currency = text(item.get("salary_currency")) or "USD"
    return f"{span} {currency}" + (f" {PERIODS.get(period, period)}" if period else "")
