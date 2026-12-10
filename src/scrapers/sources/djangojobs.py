"""Django Jobs' RSS feed (architecture/sites/djangojobs.md).

The feed holds the newest 100 jobs (about 10 days) with company, location and
work mode in its own namespace. The site's terms say nothing on automated reading.
"""

from __future__ import annotations

import xml.etree.ElementTree as ET
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from typing import Any

from scrapers.core.clock import sheet_date
from scrapers.core.ids import make_id
from scrapers.core.job import Job
from scrapers.core.location import classify
from scrapers.http import Http
from scrapers.sources.base import FetchResult, places_from_names, text

URL = "https://djangojobs.net/feed.xml"
_MODES = {"remote": "remote", "hybrid": "hybrid", "on-site": "onsite", "onsite": "onsite"}


class DjangoJobs:
    name = "djangojobs"
    option_keys = frozenset({"url"})
    used_fields = frozenset(
        {"title", "link", "guid", "pubDate", "description", "company", "location", "work_mode"}
    )
    known_fields = frozenset({"category", "apply_url", "employment_type", "rust_requirement"})

    def fetch(self, http: Http, options: dict[str, Any]) -> FetchResult:
        root = ET.fromstring(http.get_text(str(options.get("url", URL))))
        if root.find("./channel") is None:
            raise ValueError("page changed: not an RSS feed")
        result = FetchResult()
        for node in root.findall("./channel/item"):
            item = {child.tag.split("}")[-1]: child.text or "" for child in node}
            result.saw(item, "pubDate")  # RFC 822 dates: the window is set below
            when = _when(item)
            if when and (result.oldest_posted is None or when < result.oldest_posted):
                result.oldest_posted = when
            if job := parse(item, when):
                result.jobs.append(job)
        return result


def parse(item: dict[str, str], when: datetime | None) -> Job | None:
    link, guid = text(item.get("link")), text(item.get("guid"))
    company = text(item.get("company"))
    title = text(item.get("title"))
    if company:
        title = title.removesuffix(f" at {company}")
    if not link or not guid or not title:
        return None
    location = text(item.get("location"))
    mode = _MODES.get(text(item.get("work_mode")).lower()) or classify(location).work_mode
    return Job(
        site="djangojobs",
        job_id=make_id("dj-net", guid.rstrip("/").rsplit("/", 1)[-1]),
        title=title.strip(),
        job_url=link,
        apply_links=[link],
        company=company,
        location=location,
        places=places_from_names([location], mode) if location else [],
        work_mode=mode,
        posted_at=sheet_date(when) if when else None,
        description_html=text(item.get("description")),
    )


def _when(item: dict[str, str]) -> datetime | None:
    try:
        dt = parsedate_to_datetime(text(item.get("pubDate")))
    except (TypeError, ValueError):
        return None
    return (dt if dt.tzinfo else dt.replace(tzinfo=UTC)).astimezone(UTC)  # "-0000" is naive
