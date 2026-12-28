"""Built In's job list pages (architecture/sites/builtin.md).

No feed or API: each page is HTML with 25 job cards, read by their `data-id`
markers. A missing marker means the page changed (the site shows `changed`).
"""

from __future__ import annotations

import html
import re
from datetime import UTC, datetime, timedelta
from typing import Any
from urllib.parse import SplitResult, parse_qsl, urlencode, urlsplit

from scrapers.core.clock import sheet_date
from scrapers.core.ids import make_id
from scrapers.core.job import Job
from scrapers.core.location import Place, classify
from scrapers.http import Http
from scrapers.sources.base import FetchResult

BASE = "https://builtin.com"
DEFAULT_PATH = "/jobs/remote/dev-engineering"
DEFAULT_MAX_PAGES = 3
MODES = {"remote": "remote", "hybrid": "hybrid", "in-office": "onsite"}

_CARD = re.compile(r'id="job-card-(\d+)" data-id="job-card"')
_TITLE = re.compile(r'<a href="(/job/[^"]+)"[^>]*data-id="job-card-title"[^>]*>(.*?)</a>', re.S)
_COMPANY = re.compile(
    r'<a href="(/company/[^"]+)"[^>]*data-id="company-title"[^>]*>\s*<span>(.*?)</span>', re.S
)
_AGE = re.compile(
    r">\s*(?:Reposted\s+)?(\d+|An?|One)\s+(Minute|Hour|Day|Week|Month)s?\s+Ago\s*<", re.I
)
_YESTERDAY = re.compile(r">\s*(?:Reposted\s+)?Yesterday\s*<", re.I)
_ATTR = re.compile(r'<span class="font-barlow text-gray-04[^"]*"([^>]*)>([^<]*)</span>')
_PLACES = re.compile(r"data-bs-title=\"([^\"]*)\"")
_SALARY = re.compile(r"\d.*\b(Annually|Hourly|Monthly)\b", re.I)
_DAYS = {"minute": 0, "hour": 0, "day": 1, "week": 7, "month": 30}


class BuiltIn:
    name = "builtin"
    option_keys = frozenset({"path", "url", "max_pages"})
    used_fields = frozenset({"job-card", "job-card-title", "company-title", "age"})
    known_fields: frozenset[str] = frozenset({"attributes"})

    def fetch(self, http: Http, options: dict[str, Any]) -> FetchResult:
        search = _search(options)
        max_pages = int(options.get("max_pages", DEFAULT_MAX_PAGES))
        now = datetime.now(UTC)
        result = FetchResult()
        seen: set[str] = set()
        for page in range(1, max_pages + 1):
            page_html = http.get_text(_page_url(search, page))
            cards = split_cards(page_html)
            if not cards:
                if page == 1:
                    result.fields_seen.add("page")  # no cards at all: report job-card missing
                break
            for card in cards:
                job, found = parse(card, now)
                result.fields_seen.update(found)
                if job and job.job_id not in seen:
                    seen.add(job.job_id)
                    result.jobs.append(job)
            if page == max_pages:
                result.notes.append("cap hit")
        dates = [j.posted_at for j in result.jobs if j.posted_at]
        if len(dates) < len(result.jobs):  # they pass the age rule, so say so
            result.notes.append(f"no date {len(result.jobs) - len(dates)}")
        if dates:
            oldest = min(dates)
            result.oldest_posted = datetime(oldest.year, oldest.month, oldest.day, tzinfo=UTC)
        return result


def _search(options: dict[str, Any]) -> SplitResult:
    """The recorded search (`url`), or the plain list (`path`)."""
    parts = urlsplit(str(options.get("url") or BASE + str(options.get("path", DEFAULT_PATH))))
    if f"{parts.scheme}://{parts.netloc}" != BASE or not parts.path.startswith("/jobs"):
        raise ValueError(f"source.url must be a search on {BASE}/jobs")
    return parts


def _page_url(search: SplitResult, page: int) -> str:
    query = [(k, v) for k, v in parse_qsl(search.query) if k != "page"]
    if page > 1:
        query.append(("page", str(page)))
    return BASE + search.path + ("?" + urlencode(query) if query else "")


def split_cards(page_html: str) -> list[tuple[str, str]]:
    """(job id, card html) for each card on the page."""
    marks = list(_CARD.finditer(page_html))
    return [
        (m.group(1), page_html[m.start() : marks[i + 1].start() if i + 1 < len(marks) else None])
        for i, m in enumerate(marks)
    ]


def _mode(value: str) -> str | None:
    """Work mode label; "Remote or Hybrid" and "In-Office or Remote" count as remote."""
    words = set(value.lower().replace(" or ", " ").split())
    if not words or not words <= set(MODES):
        return None
    return next(MODES[m] for m in MODES if m in words)


def _age_days(card: str) -> int | None:
    m = _AGE.search(card)
    if not m:
        return 1 if _YESTERDAY.search(card) else None
    n = 1 if m.group(1).lower() in ("a", "an", "one") else int(m.group(1))
    return n * _DAYS[m.group(2).lower()]


def parse(card: tuple[str, str], now: datetime) -> tuple[Job | None, set[str]]:
    job_id, body = card
    found = {"job-card"}
    title = _TITLE.search(body)
    company = _COMPANY.search(body)
    age = _age_days(body)
    found |= {n for n, ok in (("job-card-title", title), ("company-title", company)) if ok}
    if age is not None:
        found.add("age")
    if not title:
        return None, found
    attrs = list(dict.fromkeys((a, html.unescape(v).strip()) for a, v in _ATTR.findall(body)))
    if attrs:
        found.add("attributes")
    values = [v for _, v in attrs]
    mode = next((m for v in values if (m := _mode(v))), None)
    salary = next((v for v in values if _SALARY.search(v)), "")
    tip = next((a for a, _ in attrs if "data-bs-title" in a), "")
    tip_places = _PLACES.search(tip)
    if tip_places:
        names = re.findall(r">([^<>]+)<", html.unescape(tip_places.group(1)))
    else:
        names = [
            v for v in values if not _mode(v) and v != salary and not v.lower().endswith("level")
        ]
    location = " / ".join(names)
    places = [Place(mode, classify(n).countries, classify(n).worldwide) for n in names] or [
        Place(mode, frozenset())
    ]
    url = BASE + title.group(1)
    return (
        Job(
            site="builtin",
            job_id=make_id("bi", job_id),
            title=html.unescape(re.sub(r"<[^>]+>", "", title.group(2))).strip(),
            job_url=url,
            apply_links=[url],
            company=html.unescape(company.group(2)).strip() if company else "",
            company_url=BASE + company.group(1) if company else "",
            location=location or (mode or "").title(),
            places=places,
            work_mode=mode,
            posted_at=sheet_date(now - timedelta(days=age)) if age is not None else None,
            salary=salary,
        ),
        found,
    )
