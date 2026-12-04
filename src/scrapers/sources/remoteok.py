"""Remote OK's public API (architecture/sites/remoteok.md).

Terms: link back to the Remote OK page and name Remote OK as the source, so
`job_url` is always Remote OK's URL and `job_site` is `remoteok`.
"""

from __future__ import annotations

from typing import Any

from scrapers.core.ids import make_id
from scrapers.core.job import Job
from scrapers.core.location import classify
from scrapers.http import Http
from scrapers.sources.base import FetchResult, repair_text, utc_date
from scrapers.sources.base import text as _text

URL = "https://remoteok.com/api"


class RemoteOK:
    name = "remoteok"
    option_keys: frozenset[str] = frozenset()
    used_fields = frozenset(
        {"id", "position", "url", "apply_url", "company", "location", "date", "description"}
        | {"salary_min", "salary_max"}
    )
    known_fields = frozenset(
        {"company_logo", "epoch", "logo", "original", "slug", "tags", "legal", "verified"}
    )

    def fetch(self, http: Http, options: dict[str, Any]) -> FetchResult:
        data = http.get_json(URL)
        if not isinstance(data, list):
            raise ValueError("unexpected response: not a list")
        result = FetchResult()
        for item in data:
            if isinstance(item, dict) and (job := parse(item)):
                result.jobs.append(job)
                result.saw(item, "date")
        return result


def _salary(item: dict[str, Any]) -> str:
    def num(key: str) -> int:
        try:
            return int(str(item.get(key) or 0))
        except ValueError:
            return 0

    low, high = num("salary_min"), num("salary_max")
    if not low and not high:
        return ""
    if low and high and low != high:
        return f"${low:,}–${high:,}"
    return f"${max(low, high):,}"


def text(value: object) -> str:
    # Remote OK's API double-encodes non-ASCII text.
    return repair_text(_text(value))


def parse(item: dict[str, Any]) -> Job | None:
    # Element 0 is a legal notice with no id.
    source_id = text(str(item.get("id") or ""))
    title = text(item.get("position"))
    url = text(item.get("url"))
    if not source_id or not title or not url:
        return None
    location = text(item.get("location")) or "Remote"
    place = classify(location)
    return Job(
        site="remoteok",
        job_id=make_id("rok", source_id),
        title=title,
        job_url=url,
        apply_links=[text(item.get("apply_url")) or url],
        company=text(item.get("company")),
        location=location,
        places=[place],
        work_mode="remote",
        posted_at=utc_date(item.get("date")),
        salary=_salary(item),
        description_html=text(item.get("description")),
    )
