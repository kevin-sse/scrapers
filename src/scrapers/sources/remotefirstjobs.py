"""Remote First Jobs' software-development RSS feed (architecture/sites/remotefirstjobs.md).

The feed holds the newest 100 jobs (about 10 hours) but no location, so the
job page's JobPosting data is read for each item whose title matches our
search phrases; other items are dropped before any page is fetched.
"""

from __future__ import annotations

import json
import re
import xml.etree.ElementTree as ET
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from typing import Any

from scrapers.core.clock import sheet_date
from scrapers.core.ids import make_id
from scrapers.core.job import Job
from scrapers.core.urls import company_site
from scrapers.http import Http, HttpError
from scrapers.sources.base import FetchResult, obj, places_from_names, text

FEED = "https://remotefirstjobs.com/rss/jobs/{feed}.rss"
DEFAULT_FEED = "software-development"
_LD_JSON = re.compile(r"<script[^>]*application/ld\+json[^>]*>(.*?)</script>", re.S)
_TRAILING_ID = re.compile(r"-(\d+)$")
MAX_PAGES = 25  # job pages read per run at most
MAX_SHOWN = 8  # some jobs list 150 countries


class RemoteFirstJobs:
    name = "remotefirstjobs"
    option_keys = frozenset({"queries", "feed", "max_pages"})
    used_fields = frozenset({"title", "link", "guid", "pubDate", "description"})
    known_fields: frozenset[str] = frozenset()

    def fetch(self, http: Http, options: dict[str, Any]) -> FetchResult:
        feed = str(options.get("feed") or DEFAULT_FEED)
        phrases = [str(q).lower() for q in options.get("queries") or [] if str(q).strip()]
        if not phrases:
            raise ValueError("remotefirstjobs needs search phrases (criteria title_include)")
        max_pages = int(options.get("max_pages", MAX_PAGES))
        root = ET.fromstring(http.get_text(FEED.format(feed=feed)))
        if root.find("./channel") is None:
            raise ValueError(f"{feed}: not an RSS feed")
        result = FetchResult()
        wanted = failed = no_data = 0
        for node in root.findall("./channel/item"):
            item = {child.tag.split("}")[-1]: child.text or "" for child in node}
            result.saw(item, "pubDate")  # RFC 822 dates: the window is set below
            when = _when(item)
            if when and (result.oldest_posted is None or when < result.oldest_posted):
                result.oldest_posted = when
            title, company = split_title(text(item.get("title")))
            if not title or not any(p in title.lower() for p in phrases):
                continue
            if wanted >= max_pages:
                continue  # the newest items come first; the rest wait for the next run
            wanted += 1
            try:
                posting = job_posting(http.get_text(text(item.get("link"))))
            except (HttpError, ValueError):  # ValueError covers undecodable pages
                failed += 1
                continue
            if not posting:  # no country data: skip rather than guess
                no_data += 1
                continue
            if job := parse(item, title, company, when, posting):
                result.jobs.append(job)
        result.notes.append(f"pages {wanted}, failed {failed}, no data {no_data}")
        if wanted and failed == wanted:
            raise ValueError(f"all {failed} job pages failed")
        if wanted - failed and no_data == wanted - failed:
            raise ValueError("page changed: no JobPosting data on any job page")
        return result


def split_title(value: str) -> tuple[str, str]:
    """("Engineer", "Acme") from "Engineer at Acme"; the company follows the last " at "."""
    title, sep, company = value.rpartition(" at ")
    return (title.strip(), company.strip()) if sep else (value.strip(), "")


def job_posting(page_html: str) -> dict[str, Any]:
    """The page's schema.org JobPosting, or {} when it has none."""
    for block in _LD_JSON.findall(page_html):
        try:
            data = json.loads(block)
        except json.JSONDecodeError:
            continue
        nodes = data if isinstance(data, list) else [data]
        if len(nodes) == 1 and isinstance(nodes[0], dict) and "@graph" in nodes[0]:
            graph = nodes[0]["@graph"]
            nodes = graph if isinstance(graph, list) else []
        for node in nodes:
            if isinstance(node, dict) and node.get("@type") == "JobPosting":
                return node
    return {}


def organization_site(posting: dict[str, Any]) -> str:
    """The hiring company's own website from a JobPosting, or ""."""
    links = obj(posting.get("hiringOrganization")).get("sameAs")
    for link in links if isinstance(links, list) else [links]:
        if site := company_site(text(link)):
            return site
    return ""


def page_company_site(http: Http, job: Job) -> str:
    """The same, read from the job's own page."""
    return organization_site(job_posting(http.get_text(job.job_url)))


def parse(
    item: dict[str, str],
    title: str,
    company: str,
    when: datetime | None,
    posting: dict[str, Any],
) -> Job | None:
    link = text(item.get("link"))
    guid = text(item.get("guid")) or link
    if not link or not guid:
        return None
    m = _TRAILING_ID.search(guid)
    remote = posting.get("jobLocationType") == "TELECOMMUTE"
    mode = "remote" if remote else None
    countries = _country_names(posting.get("applicantLocationRequirements"))
    return Job(
        site="remotefirstjobs",
        job_id=make_id("rfj", m.group(1) if m else guid),
        title=title,
        job_url=link,
        apply_links=[link],
        company=company,
        company_url=organization_site(posting),
        location=_location(countries),
        places=places_from_names(countries, mode),
        work_mode=mode,
        posted_at=sheet_date(when) if when else None,
        description_html=text(item.get("description")),
    )


def _location(countries: list[str]) -> str:
    shown = countries[:MAX_SHOWN]
    extra = len(countries) - len(shown)
    return "; ".join(shown) + (f" (+{extra} more)" if extra else "")


def _country_names(value: Any) -> list[str]:
    entries = value if isinstance(value, list) else [value]
    names: list[str] = []
    for entry in entries:
        name = entry.get("name") if isinstance(entry, dict) else entry
        if isinstance(name, str) and name.strip():
            names.append(name.strip())
    return names


def _when(item: dict[str, str]) -> datetime | None:
    try:
        return parsedate_to_datetime(text(item.get("pubDate"))).astimezone(UTC)
    except (TypeError, ValueError):
        return None
