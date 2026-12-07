"""We Work Remotely's RSS feeds (architecture/sites/wwr.md).

Each feed holds the newest ~25 jobs of one category. Item titles read
"Company: Title"; the description starts with the company's homepage.
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from datetime import datetime
from email.utils import parsedate_to_datetime
from typing import Any

from scrapers.core.clock import sheet_date
from scrapers.core.ids import url_id
from scrapers.core.job import Job
from scrapers.core.location import classify
from scrapers.http import Http
from scrapers.sources.base import FetchResult, text

FEED = "https://weworkremotely.com/categories/{feed}.rss"
# The combined "remote-programming-jobs" feed stopped updating in November 2026.
DEFAULT_FEEDS = [
    "remote-full-stack-programming-jobs",
    "remote-back-end-programming-jobs",
    "remote-front-end-programming-jobs",
]
_HOMEPAGE = re.compile(r"<strong>URL:</strong>\s*<a href=\"([^\"]+)\"")


class WeWorkRemotely:
    name = "wwr"
    option_keys = frozenset({"feeds"})
    used_fields = frozenset({"title", "link", "guid", "pubDate", "region", "description"})
    known_fields = frozenset(
        {"category", "content", "country", "expires_at", "skills", "state", "type"}
    )

    def fetch(self, http: Http, options: dict[str, Any]) -> FetchResult:
        feeds = options.get("feeds") or DEFAULT_FEEDS
        if not isinstance(feeds, list) or not all(isinstance(f, str) for f in feeds):
            raise ValueError("source.feeds must be a list of feed names")
        result = FetchResult()
        seen: set[str] = set()
        for feed in feeds:
            root = ET.fromstring(http.get_text(FEED.format(feed=feed)))
            items = root.findall("./channel/item")
            if root.find("./channel") is None:
                raise ValueError(f"{feed}: not an RSS feed")
            for node in items:
                item = {child.tag.split("}")[-1]: child.text or "" for child in node}
                result.saw(item, "pubDate")  # RFC 822 dates: the window is set below
                when = _when(item)
                if when and (result.oldest_posted is None or when < result.oldest_posted):
                    result.oldest_posted = when
                job = parse(item)
                if job and job.job_id not in seen:
                    seen.add(job.job_id)
                    result.jobs.append(job)
        return result


def _when(item: dict[str, Any]) -> datetime | None:
    try:
        return parsedate_to_datetime(text(item.get("pubDate")))
    except (TypeError, ValueError):
        return None


def parse(item: dict[str, Any]) -> Job | None:
    guid = text(item.get("guid")) or text(item.get("link"))
    company, sep, title = text(item.get("title")).partition(": ")
    if not guid or not sep or not title:
        return None
    when = _when(item)
    region = text(item.get("region")) or "Remote"
    homepage = _HOMEPAGE.search(text(item.get("description")))
    return Job(
        site="wwr",
        job_id=url_id("wwr", guid),
        title=title.strip(),
        job_url=guid,
        apply_links=[guid],
        company=company.strip(),
        company_url=homepage.group(1) if homepage else "",
        location=region,
        places=[classify(region)],
        work_mode="remote",
        posted_at=sheet_date(when) if when else None,
        description_html=text(item.get("description")),
    )
