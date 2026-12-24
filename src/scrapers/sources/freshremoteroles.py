"""Fresh Remote Roles' public API (architecture/sites/freshremoteroles.md).

Its terms ask programs to use this API and to link to the site's own job page.
"""

from __future__ import annotations

from typing import Any
from urllib.parse import urljoin

from scrapers.core.ids import make_id
from scrapers.core.job import Job
from scrapers.core.location import Place
from scrapers.http import Http
from scrapers.sources.base import FetchResult, obj, text, utc_date

URL = "https://freshremoteroles.com/api/v1/jobs"
DEFAULT_DIRECTION = "engineering"
MAX_PAGES = 15  # 100 jobs each; engineering had 9 pages when this was built


class FreshRemoteRoles:
    name = "freshremoteroles"
    option_keys = frozenset({"direction", "max_pages"})
    used_fields = frozenset(
        {"id", "title", "company", "url", "worldwide", "countries", "location"}
        | {"published_at", "salary"}
    )
    known_fields = frozenset({"direction", "regions", "employment_type", "levels", "technologies"})

    def fetch(self, http: Http, options: dict[str, Any]) -> FetchResult:
        result = FetchResult()
        params = {"direction": str(options.get("direction") or DEFAULT_DIRECTION)}
        data = http.get_json(URL, params)
        for page in range(1, int(options.get("max_pages", MAX_PAGES)) + 1):
            items = data.get("jobs") if isinstance(data, dict) else None
            if not isinstance(items, list):
                raise ValueError("unexpected response: no jobs list")
            for item in items:
                if isinstance(item, dict):
                    result.saw(item, "published_at")
                    if job := parse(item):
                        result.jobs.append(job)
            if page == 1:
                result.notes.append(f"total {data.get('total')}")
            following = text(data.get("next"))
            if not following:
                result.complete = True
                return result
            if page < int(options.get("max_pages", MAX_PAGES)):
                # `next` pins the catalog version; the API refuses a page number without it.
                data = http.get_json(urljoin(URL, following))
        result.notes.append("cap hit")
        return result


def parse(item: dict[str, Any]) -> Job | None:
    source_id, title, url = (text(item.get(k)) for k in ("id", "title", "url"))
    if not source_id or not title or not url:
        return None
    codes = frozenset(c for c in item.get("countries") or [] if isinstance(c, str))
    worldwide = item.get("worldwide") is True
    return Job(
        site="freshremoteroles",
        job_id=make_id("frr", source_id),
        title=title,
        job_url=url,
        apply_links=[url],
        company=text(item.get("company")),
        location=text(item.get("location")),
        places=[Place("remote", codes, worldwide)],
        work_mode="remote",  # the site lists fully remote jobs only
        posted_at=utc_date(item.get("published_at")),
        salary=text(obj(item.get("salary")).get("label")),
    )
