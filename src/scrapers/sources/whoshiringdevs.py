"""Who's Hiring Devs' RSS feed (architecture/sites/whoshiringdevs.md).

Developer jobs people posted on social sites. The place is only in the item's
one-line description: "<title> at <company> – remote · us. Level: Senior."
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from typing import Any

from scrapers.core.clock import sheet_date
from scrapers.core.ids import make_id
from scrapers.core.job import Job
from scrapers.http import Http
from scrapers.sources.base import FetchResult, places_from_names, text

FEED = "https://whoshiringdevs.com/feed.xml"
_TRAILING_ID = re.compile(r"-(\d+)/?$")
_MODE = re.compile(r"(remote|hybrid|on-site)\b(?:\s*[·,]\s*)?", re.I)
# The facts after the place: "Level: …", "Stack: …" or a contract type.
_FACTS = re.compile(r"\.(?:\s+(?:Level:|Stack:|(?:Full|Part)-time|Contract|Internship)|\s*$)")


class WhosHiringDevs:
    name = "whoshiringdevs"
    option_keys: frozenset[str] = frozenset()
    used_fields = frozenset({"title", "link", "pubDate", "description"})
    known_fields = frozenset({"guid", "category"})

    def fetch(self, http: Http, options: dict[str, Any]) -> FetchResult:
        root = ET.fromstring(http.get_text(FEED))
        if root.find("./channel") is None:
            raise ValueError("not an RSS feed")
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
    heading, link = text(item.get("title")), text(item.get("link"))
    title, _, company = heading.rpartition(" at ")
    m = _TRAILING_ID.search(link)
    if not title or not m:
        return None
    mode, place = split_place(text(item.get("description")), heading)
    return Job(
        site="whoshiringdevs",
        job_id=make_id("whd", m.group(1)),
        title=title.strip(),
        job_url=link,
        apply_links=[link],
        company=company.strip(),
        location=place,
        places=places_from_names([place], mode) if place else [],
        work_mode=mode,
        posted_at=sheet_date(when) if when else None,
    )


def split_place(description: str, heading: str) -> tuple[str | None, str]:
    """(work mode, place) from the description; (None, "") when it names neither."""
    rest = description.removeprefix(heading).lstrip()
    if not rest.startswith("–"):
        return None, ""
    rest = rest[1:].strip()
    end = _FACTS.search(rest)
    rest = rest[: end.start()] if end else rest
    m = _MODE.match(rest)
    if m:
        return m.group(1).lower().replace("on-site", "onsite"), rest[m.end() :].strip()
    # The site marks remote jobs, so a bare city is a job at that office.
    return "onsite", rest.strip()


def _when(item: dict[str, str]) -> datetime | None:
    try:
        return parsedate_to_datetime(text(item.get("pubDate"))).astimezone(UTC)
    except (TypeError, ValueError):
        return None
