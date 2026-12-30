"""TopStartups' job cards (architecture/sites/topstartups.md).

One search per title phrase with `job_location=Remote`; each page shows the
12 newest cards (about 10 days). Only page 1 is read. Cards
give only a relative date ("Posted: 2 days ago"), turned into a date here.
"""

from __future__ import annotations

import html
import re
from datetime import UTC, date, datetime, time, timedelta
from typing import Any

from scrapers.core.clock import sheet_date
from scrapers.core.ids import make_id
from scrapers.core.job import Job
from scrapers.core.location import classify
from scrapers.http import Http
from scrapers.sources.base import FetchResult, places_from_names

URL = "https://topstartups.io/jobs/"
PAGE_SIZE = 12  # cards per page; only page 1 is read
_NO_RESULTS = re.compile(r'id="count_results">\s*0 jobs')
_CARD_SPLIT = 'id="item-card-filter"'
_COMPANY = re.compile(r'id="startup-website-link"[^>]*>\s*<h7[^>]*>(.*?)</h7>', re.S)
_SITE = re.compile(r'<a\b[^>]*\bhref\s*=\s*"([^"]+)"[^>]*id="startup-website-link"[^>]*>\s*<h7')
_TITLE = re.compile(
    r'<a\b[^>]*\bhref\s*=\s*"([^"]+)"[^>]*>\s*<h5[^>]*id="job-title"[^>]*>(.*?)</h5>', re.S
)
_LOCATION = re.compile(r'fa-map-marker-alt"></i>(.*?)</h7>', re.S)
_POSTED = re.compile(r"Posted:\s*([^<]+)")
_CARD_ID = re.compile(r'id="collapseExample(\d+)"')
_SIZE = re.compile(r'id="company-size-tags">([^<]*employees)<')
_AGO = re.compile(r"(\d+|an?)\s+(minute|hour|day|week|month|year)s?\s+ago")
_NEW_BADGE = re.compile(r"\s*New$")
_DAYS = {"minute": 0, "hour": 0, "day": 1, "week": 7, "month": 30, "year": 365}


class TopStartups:
    name = "topstartups"
    option_keys = frozenset({"queries"})
    # HTML cards: the "fields" are the card parts the parser needs.
    used_fields = frozenset({"title", "apply_url", "company", "location", "posted", "card_id"})
    known_fields = frozenset({"size", "company_url"})

    def fetch(self, http: Http, options: dict[str, Any]) -> FetchResult:
        queries = [str(q) for q in options.get("queries") or [] if str(q).strip()]
        if not queries:
            raise ValueError("topstartups needs search phrases (criteria title_include)")
        today = sheet_date(datetime.now(UTC))
        result = FetchResult()
        seen: set[str] = set()
        reaches: list[datetime] = []  # how far back each full page went
        for query in queries:
            page = http.get_text(URL, {"role": query, "job_location": "Remote"})
            found = cards(page)
            if not found and not _NO_RESULTS.search(page):
                raise ValueError("page changed: no job cards")
            oldest: datetime | None = None
            titles: list[str] = []
            for card in found:
                result.saw(card, "")  # relative dates: the window is set below
                posted = posted_on(str(card.get("posted", "")), today)
                if posted:
                    noon = datetime.combine(posted, time(12), UTC)
                    oldest = noon if oldest is None or noon < oldest else oldest
                job = parse(card, posted)
                if job:
                    titles.append(job.title)
                if job and job.job_id not in seen:
                    seen.add(job.job_id)
                    result.jobs.append(job)
            result.searched[query] = titles
            if len(found) >= PAGE_SIZE and oldest:  # a short page holds every match
                reaches.append(oldest)
        # The shortest reach of any full page is what the interval must stay inside.
        result.oldest_posted = max(reaches) if reaches else None
        result.complete = not reaches
        return result


def cards(page_html: str) -> list[dict[str, Any]]:
    """One dict per job card, holding only the parts found in it."""
    out: list[dict[str, Any]] = []
    for chunk in page_html.split(_CARD_SPLIT)[1:]:
        card: dict[str, Any] = {}
        if m := _TITLE.search(chunk):
            # The site appends a "New" badge to fresh titles' text ("Backend EngineerNew").
            title = _NEW_BADGE.sub("", _clean(m.group(2)))
            card["apply_url"], card["title"] = m.group(1).strip(), title
        for key, rx in (("company", _COMPANY), ("location", _LOCATION), ("posted", _POSTED)):
            if m := rx.search(chunk):
                card[key] = _clean(m.group(1))
        if m := _SITE.search(chunk):
            card["company_url"] = html.unescape(m.group(1))
        if m := _CARD_ID.search(chunk):
            card["card_id"] = m.group(1)
        if m := _SIZE.search(chunk):
            card["size"] = m.group(1)
        out.append(card)
    return out


def posted_on(value: str, today: date) -> date | None:
    """The date a relative "2 days ago" stamp means, at day precision."""
    value = value.lower().strip()
    if value in ("today", "just now"):
        return today
    if value == "yesterday":
        return today - timedelta(days=1)
    m = _AGO.search(value)
    if not m:
        return None
    count = 1 if m.group(1) in ("a", "an") else int(m.group(1))
    return today - timedelta(days=count * _DAYS[m.group(2)])


def parse(card: dict[str, Any], posted: date | None) -> Job | None:
    title, url, card_id = card.get("title"), card.get("apply_url"), card.get("card_id")
    if not title or not url or not card_id:
        return None
    location = str(card.get("location", ""))
    # job_location=Remote is a text search, so "Hybrid - New York" can match too.
    mode = classify(location).work_mode or "remote"
    return Job(
        site="topstartups",
        job_id=make_id("ts", card_id),
        title=str(title),
        job_url=str(url),  # the company's own posting
        apply_links=[str(url)],
        company=str(card.get("company", "")),
        company_url=str(card.get("company_url", "")),
        location=location,
        places=places_from_names([location], None),
        work_mode=mode,
        posted_at=posted,
    )


def _clean(value: str) -> str:
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", value)).split())
