"""a16z's portfolio jobs board (architecture/sites/a16z.md).

One filtered page (software engineer, US, remote, newest first) holds 25 jobs,
about two weeks' worth. The site ignores unknown filter names silently, so
the filters it echoes back are checked before the jobs are trusted.
"""

from __future__ import annotations

from typing import Any

from scrapers.core.ids import make_id
from scrapers.core.job import Job
from scrapers.core.location import Place
from scrapers.http import Http
from scrapers.sources import nextflight
from scrapers.sources.base import FetchResult, places_from_names, text, utc_date

URL = "https://jobs.a16z.com/jobs"
PARAMS = {
    "jobTypes": "software-engineer",
    "locations": "country:us",
    "remoteOnly": "1",
    "sort": "recent",
}
# What the page echoes back when the filters above were applied.
EXPECTED = (
    '"roles":["software-engineer"]',
    '"locations":["country:us"]',
    '"remoteMode":["remote"]',
)


class A16z:
    name = "a16z"
    option_keys = frozenset({"job_type"})
    used_fields = frozenset(
        {"id", "title", "apply_url", "location", "remote", "posted_at", "company_name"}
        | {"compensation_summary"}
    )
    known_fields = frozenset(
        {"active", "ats_posting_id", "company_band", "company_id", "company_logo"}
        | {"company_markets", "company_slug", "company_stage", "department", "description_html"}
        | {"employment_type", "external_id", "featured", "functions", "funding_stage", "hybrid"}
        | {"is_internship", "job_functions", "job_markets", "job_types", "locations"}
        | {"normalized_locations", "regions", "role_category", "salary_currency", "salary_max"}
        | {"salary_min", "salary_period", "seniorities", "team", "workplace_type"}
    )

    def fetch(self, http: Http, options: dict[str, Any]) -> FetchResult:
        params = PARAMS | {"jobTypes": str(options.get("job_type", PARAMS["jobTypes"]))}
        data = nextflight.payload(http.get_text(URL, params))
        expected = (f'"roles":["{params["jobTypes"]}"]', *EXPECTED[1:])
        echoed = data.replace('\\"', '"')  # the filter state is an escaped JSON string
        missing = [e for e in expected if e not in echoed]
        if missing:
            raise ValueError(f"page changed: filter not applied ({missing[0]})")
        initial = nextflight.object_at(data, '{"initialData"')["initialData"]
        jobs = initial.get("jobs") if isinstance(initial, dict) else None
        if not isinstance(jobs, list):
            raise ValueError("page changed: no jobs list")
        result = FetchResult()
        result.notes.append(f"total {initial.get('total')}")
        for item in jobs:
            if not isinstance(item, dict):
                continue
            result.saw(item, "posted_at")
            if job := parse(item):
                result.jobs.append(job)
        return result


def parse(item: dict[str, Any]) -> Job | None:
    source_id = text(item.get("id")).removeprefix("ats:")
    title = text(item.get("title"))
    url = text(item.get("apply_url"))
    if not source_id or not title or not url or item.get("remote") is not True:
        return None
    return Job(
        site="a16z",
        job_id=make_id("a16z", source_id),
        title=title,
        job_url=url,  # the company's own posting
        apply_links=[url],
        company=text(item.get("company_name")),
        location=text(item.get("location")),
        places=_places(text(item.get("location"))),
        work_mode="remote",
        posted_at=utc_date(item.get("posted_at")),
        salary=text(item.get("compensation_summary")),
    )


def _places(location: str) -> list[Place]:
    """Remote places in "NYC; Remote - Canada" style text; remote US when none is named.

    The country:us filter also returns US-office jobs that are remote elsewhere,
    so only the parts marked remote count.
    """
    parts = [p.strip() for p in location.split(";") if p.strip()]
    remote = [p for p in places_from_names(parts, None) if p.work_mode == "remote"]
    if any(p.countries or p.worldwide for p in remote):
        return [Place("remote", p.countries, p.worldwide) for p in remote]
    return [Place("remote", frozenset({"US"}))]
