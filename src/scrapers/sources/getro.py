"""Investors' job boards built by Getro (architecture/sites/getro.md).

One reader for every board. A page holds the 20 newest jobs of its search and there is
no second page, so each board gets two searches: remote in the US, and remote anywhere
(some jobs name no country). Now and then a page comes without its jobs and stays that way
for a minute, so it is asked again after that.
"""

from __future__ import annotations

import json
import re
from datetime import datetime
from typing import Any
from urllib.parse import parse_qsl, urlsplit

from scrapers.core.ids import make_id
from scrapers.core.job import Job
from scrapers.core.location import classify
from scrapers.http import Http
from scrapers.sources.base import FetchResult, obj, text, utc_date, utc_datetime

PAGE_SIZE = 20
TRIES = 3
CACHED_S = 65  # the site keeps an answer, also one without jobs, for 60 s
FIELD = {"job_functions": "Software Engineering"}
SEARCHES = (
    FIELD | {"searchable_location_option": "remote", "searchable_locations": "United States"},
    FIELD | {"searchable_locations": "Remote"},
)
_NEXT_DATA = re.compile(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', re.S)
_MODES = {"remote": "remote", "hybrid": "hybrid", "on_site": "onsite"}


class Getro:
    # Search addresses copied from the board replace the two built-in searches.
    option_keys = frozenset({"url"})
    takes_url_list = True  # so that searches without jobs share one wait
    used_fields = frozenset(
        {"id", "title", "url", "createdAt", "workMode", "locations", "searchableLocations"}
        | {"organization", "compensationPublic", "compensationAmountMinCents"}
        | {"compensationAmountMaxCents", "compensationCurrency", "compensationPeriod"}
    )
    known_fields = frozenset(
        {"compensationOffersEquity", "featured", "hasDescription", "locationDetails"}
        | {"seniority", "skills", "slug", "source", "weight"}
    )

    def __init__(self, name: str, url: str) -> None:
        self.name = name
        self.url = url

    def fetch(self, http: Http, options: dict[str, Any]) -> FetchResult:
        result = FetchResult()
        seen: set[str] = set()
        reaches: list[datetime] = []  # how far back each full page went
        searches = self._searches(options)
        waiting = searches
        for attempt in range(TRIES):
            if attempt:
                http.pause(CACHED_S)
            empty = []
            for n, params in enumerate(waiting):
                if n:
                    http.pause(1)  # robots.txt: Crawl-delay 1
                items = found(http, self.url, params)
                if not items:
                    empty.append(params)
                dates = [d for i in items if (d := utc_datetime(i.get("createdAt")))]
                if len(items) >= PAGE_SIZE and dates:  # a short page holds every match
                    reaches.append(min(dates))
                for item in items:
                    result.saw(item, "createdAt")
                    job = parse(self.name, item)
                    if job and job.job_id not in seen:
                        seen.add(job.job_id)
                        result.jobs.append(job)
            waiting = empty
            if not waiting:
                break
        # Your own search may really have no jobs; the built-in ones always do.
        if len(waiting) == len(searches) and not options.get("url"):
            raise ValueError("the board answered without its jobs every time")
        if waiting:
            result.notes.append(f"searches without jobs {len(waiting)} of {len(searches)}")
        result.oldest_posted = max(reaches, default=None)
        result.complete = not reaches and not waiting
        return result

    def _searches(self, options: dict[str, Any]) -> list[dict[str, str]]:
        urls = options.get("url")
        if not urls:
            return list(SEARCHES)
        own = urlsplit(self.url)
        searches = []
        for url in urls if isinstance(urls, list) else [urls]:
            parts = urlsplit(str(url))
            if parts.netloc != own.netloc or parts.path.rstrip("/") != own.path:
                raise ValueError(f"source.url must be a search on {self.url}")
            searches.append(dict(parse_qsl(parts.query)))
        return searches


BOARDS = (
    Getro("accel", "https://jobs.accel.com/jobs"),
    Getro("generalcatalyst", "https://jobs.generalcatalyst.com/jobs"),
    Getro("khosla", "https://jobs.khoslaventures.com/jobs"),
    Getro("insightpartners", "https://jobs.insightpartners.com/jobs"),
    Getro("lererhippeau", "https://jobs.lererhippeau.com/jobs"),
    Getro("purposejobs", "https://www.purpose.jobs/discover/jobs"),
)


def found(http: Http, url: str, params: dict[str, str]) -> list[dict[str, Any]]:
    """The jobs in the page's own data."""
    m = _NEXT_DATA.search(http.get_text(url, params))
    if not m:
        raise ValueError("page changed: no __NEXT_DATA__ script")
    try:
        jobs = json.loads(m[1])["props"]["pageProps"]["initialState"]["jobs"]["found"]
    except (KeyError, TypeError, json.JSONDecodeError) as e:
        raise ValueError(f"page changed: no jobs list ({e})") from e
    if not isinstance(jobs, list):
        raise ValueError("page changed: the jobs are not a list")
    return [j for j in jobs if isinstance(j, dict)]


def _salary(item: dict[str, Any]) -> str:
    if not item.get("compensationPublic"):
        return ""
    ends = [item.get(f"compensationAmount{end}Cents") for end in ("Min", "Max")]
    amounts = [f"{e / 100:,.0f}" for e in ends if isinstance(e, int | float) and e]
    if not amounts:
        return ""
    period = text(item.get("compensationPeriod"))
    per = f"per {period}" if period and period != "period_not_defined" else ""
    span = "–".join(dict.fromkeys(amounts))
    return " ".join(x for x in (span, text(item.get("compensationCurrency")), per) if x)


def parse(site: str, item: dict[str, Any]) -> Job | None:
    title, url = text(item.get("title")), text(item.get("url"))
    if not item.get("id") or not title or not url:
        return None
    locations = [x for x in item.get("locations") or [] if isinstance(x, str)]
    wider = [x for x in item.get("searchableLocations") or [] if isinstance(x, str)]
    place = classify("; ".join([*locations, *wider]))
    return Job(
        site=site,
        # The same job has the same id on every board, so a second board doesn't add it again.
        job_id=make_id("getro", str(item["id"])),
        title=title,
        job_url=url,
        apply_links=[url],
        company=text(obj(item.get("organization")).get("name")),
        location="; ".join(locations),
        places=[place],
        work_mode=_MODES.get(text(item.get("workMode"))) or place.work_mode,
        posted_at=utc_date(item.get("createdAt")),
        salary=_salary(item),
    )
