"""Workable's all-company job search (architecture/sites/workable.md).

Undocumented public API; results are sorted by relevance, not date, so every
page of every query is read (up to `max_pages`).
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from scrapers.core.ids import make_id
from scrapers.core.job import Job
from scrapers.core.location import Place, classify, country_code
from scrapers.http import Http, HttpError
from scrapers.sources.base import FetchResult, text, utc_date

URL = "https://jobs.workable.com/api/v1/jobs"
TOO_MANY = 429
DEFAULT_QUERIES = ["software engineer", "software developer", "full stack", "backend", "frontend"]
DEFAULT_MAX_PAGES = 20
MODES = {"remote": "remote", "hybrid": "hybrid", "on_site": "onsite", "onsite": "onsite"}


class Workable:
    name = "workable"
    option_keys = frozenset({"queries", "max_pages"})
    used_fields = frozenset(
        {"id", "title", "url", "company", "location", "locations", "workplace", "created"}
        | {"description", "requirementsSection", "benefitsSection"}
    )
    known_fields = frozenset(
        {"department", "employmentType", "isFeatured", "language"}
        | {"socialSharingDescription", "state", "updated"}
    )

    def fetch(self, http: Http, options: dict[str, Any]) -> FetchResult:
        queries = options.get("queries") or DEFAULT_QUERIES
        max_pages = int(options.get("max_pages", DEFAULT_MAX_PAGES))
        if not isinstance(queries, list) or not all(isinstance(q, str) for q in queries):
            raise ValueError("source.queries must be a list of text")
        # Runs can be rate limited part way; a different first query each hour spreads the reads.
        queries = rotate(queries, datetime.now(UTC).hour)
        result = FetchResult()
        seen: set[str] = set()
        pages = 0
        capped = False
        limited = False
        for query in queries:
            if limited:
                break
            token: str | None = None
            titles: list[str] = []
            for page in range(max_pages):
                params = {"query": query, "location": "United States", "workplace": "remote"}
                if token:
                    params["pageToken"] = token
                try:
                    data = http.get_json(URL, params)
                except HttpError as e:
                    # Rate limited part way: keep what was read; the run is just incomplete.
                    if e.status != TOO_MANY or not pages:
                        raise
                    result.notes.append(f"rate limited after {pages} pages at {query!r}")
                    limited = True
                    break
                pages += 1
                for item in data.get("jobs") or []:
                    job = parse(item)
                    if job:
                        result.saw(item, "created")
                        titles.append(job.title)
                    if job and job.job_id not in seen:
                        seen.add(job.job_id)
                        result.jobs.append(job)
                token = data.get("nextPageToken") or None
                if not token:
                    break
                if page == max_pages - 1:
                    result.notes.append(f"cap hit: {query!r}")
                    capped = True
            if not limited:
                result.searched[query] = titles
        merged = merge_city_copies(result.jobs)
        notes = [f"pages {pages}"]
        if len(merged) < len(result.jobs):
            notes.append(f"city copies merged {len(result.jobs) - len(merged)}")
        # Every page of every query read: nothing older can fall off between runs.
        return FetchResult(
            merged,
            notes + result.notes,
            result.oldest_posted,
            not (capped or limited),
            result.fields_seen,
            searched=result.searched,
        )


def rotate(queries: list[str], turn: int) -> list[str]:
    start = turn % len(queries) if queries else 0
    return queries[start:] + queries[:start]


def merge_city_copies(jobs: list[Job]) -> list[Job]:
    """One job per company + title + posted date; Workable lists a role once per city.

    The kept id is the smallest in the group, so it stays the same from run to run
    while the copies stay listed.
    """
    groups: dict[tuple[str, str, object], list[Job]] = {}
    for job in jobs:
        key = (job.company.strip().lower(), " ".join(job.title.lower().split()), job.posted_at)
        groups.setdefault(key, []).append(job)
    out: list[Job] = []
    for group in groups.values():
        group.sort(key=lambda j: j.job_id)
        keep = group[0]
        if len(group) > 1:
            locations = list(dict.fromkeys(j.location for j in group if j.location))
            keep.location = " / ".join(locations)
            keep.places = [p for j in group for p in j.places]
        out.append(keep)
    return out


def parse(item: dict[str, Any]) -> Job | None:
    job_uuid = text(item.get("id"))
    title = text(item.get("title"))
    url = text(item.get("url"))
    if not job_uuid or not title or not url:
        return None
    company = item.get("company") or {}
    loc = item.get("location") or {}
    parts = [text(loc.get("city")), text(loc.get("subregion")), text(loc.get("countryName"))]
    location = ", ".join(p for p in parts if p)
    mode = MODES.get(text(item.get("workplace")).lower())

    places: list[Place] = []
    names = [text(loc.get("countryName"))]
    names += [n for n in item.get("locations") or [] if isinstance(n, str)]
    for name in names:
        code = country_code(name) if name else None
        if code:
            places.append(Place(mode, frozenset({code})))
        elif name and name.upper() != "TELECOMMUTE":
            places.append(classify(name))
    description = " ".join(
        text(item.get(k)) for k in ("description", "requirementsSection", "benefitsSection")
    )
    return Job(
        site="workable",
        job_id=make_id("wk", job_uuid),
        title=title,
        job_url=url,
        apply_links=[url],
        company=text(company.get("title")),
        company_url=text(company.get("website")) or text(company.get("url")),
        location=location or "Remote",
        places=places,
        work_mode=mode,
        posted_at=utc_date(item.get("created")),
        description_html=description,
    )
