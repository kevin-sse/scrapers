"""Finds new Greenhouse, Lever and Ashby boards (architecture/company-discovery.md).

Runs as the `discovery` row of the Scrapers tab. Candidates come from three places,
best first: ATS links already in the Jobs sheet, HN "Who is hiring?" threads, and
the YC hiring list. Each new board is read once; boards that pass the size check
go into `_companies`, the rest into `_rejected` with the reason.
"""

from __future__ import annotations

import html
import logging
import re
from collections.abc import Callable, Iterable, Iterator
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any
from urllib.parse import unquote

from scrapers.companies import ATS, NO_ATS, Company, Registry
from scrapers.core.clock import stamp
from scrapers.core.criteria import Rules
from scrapers.core.job import Job
from scrapers.core.sheets import SheetsClient
from scrapers.core.table import DATE_TAB, Header, a1, cell
from scrapers.http import Http, HttpError
from scrapers.sources.base import FetchResult, Source
from scrapers.sources.greenhouse import BoardsFailed

log = logging.getLogger(__name__)

SITE = "discovery"
OPTION_KEYS = frozenset(
    {"max_open_jobs", "max_checks", "jobs_days", "hn_months", "yc_max_team", "yc_min_launch_year"}
)
DEFAULTS: dict[str, int] = {
    "max_open_jobs": 100,  # larger companies are already covered by the aggregators
    "max_checks": 300,  # board calls per run
    "jobs_days": 14,
    "hn_months": 12,
    "yc_max_team": 200,
    "yc_min_launch_year": 2022,
}
HN_SEARCH = "https://hn.algolia.com/api/v1/search_by_date"
HN_ITEM = "https://hn.algolia.com/api/v1/items/{id}"
YC_HIRING = "https://yc-oss.github.io/api/companies/hiring.json"
YC_REGIONS = frozenset({"Remote", "Fully Remote"})

# US-hosted boards only: the .eu hosts are separate APIs.
_LINK = re.compile(
    r"https?://(?:"
    r"(?:boards|job-boards)\.greenhouse\.io/(?:embed/job_board\?for=)?(?P<gh>[A-Za-z0-9_-]+)"
    r"|jobs\.lever\.co/(?P<lv>[A-Za-z0-9_.-]+)"
    r"|jobs\.ashbyhq\.com/(?P<ab>[A-Za-z0-9_.%-]+)"
    r")"
)
_GROUP_ATS = {"gh": "greenhouse", "lv": "lever", "ab": "ashby"}
_NOT_BOARDS = frozenset({"embed", "v1", "api", "jobs"})


@dataclass(frozen=True)
class Candidate:
    ats: str  # "" when the board is a guess to try on each ATS
    slugs: tuple[str, ...]
    company: str
    source: str


def ats_links(text: str) -> Iterator[tuple[str, str]]:
    """(ats, board) for every Greenhouse, Lever or Ashby board link in `text`."""
    for m in _LINK.finditer(html.unescape(text)):
        for group, ats in _GROUP_ATS.items():
            slug = m.group(group)
            if slug:
                slug = unquote(slug).strip(" .")
                if slug and slug.lower() not in _NOT_BOARDS:
                    yield ats, slug


def from_jobs_sheet(client: SheetsClient, sheet_id: str, days: int) -> list[Candidate]:
    tabs = sorted(t.title for t in client.tabs(sheet_id) if DATE_TAB.match(t.title))[-days:]
    out: list[Candidate] = []
    for grid in client.get(sheet_id, [a1(t) for t in tabs]) if tabs else []:
        if not grid:
            continue
        header = Header(grid[0])
        cols = [header.find(n) for n in ("job_url", "apply_links")]
        company = header.find("company")
        for row in grid[1:]:
            for ats, slug in ats_links(" ".join(cell(row, c) for c in cols)):
                out.append(Candidate(ats, (slug,), cell(row, company), "jobs"))
    return out


def from_hn(http: Http, months: int) -> list[Candidate]:
    data = http.get_json(
        HN_SEARCH,
        {"tags": "story,author_whoishiring", "query": "who is hiring", "hitsPerPage": "40"},
    )
    hits = data.get("hits") or [] if isinstance(data, dict) else []
    threads = [
        h
        for h in hits
        if isinstance(h, dict) and str(h.get("title", "")).startswith("Ask HN: Who is hiring?")
    ][:months]
    out: list[Candidate] = []
    for thread in threads:
        item = http.get_json(HN_ITEM.format(id=thread.get("objectID")))
        for post in item.get("children") or [] if isinstance(item, dict) else []:
            text = str(post.get("text") or "") if isinstance(post, dict) else ""
            company = re.sub(r"<[^>]+>", " ", html.unescape(text)).split("|", 1)[0].strip()
            for ats, slug in ats_links(text):
                out.append(Candidate(ats, (slug,), company[:80], "hn"))
    return out


def from_yc(http: Http, max_team: int, min_year: int) -> list[Candidate]:
    since = datetime(min_year, 1, 1, tzinfo=UTC).timestamp()
    out: list[Candidate] = []
    data = http.get_json(YC_HIRING)
    for co in data if isinstance(data, list) else []:
        if not isinstance(co, dict) or not YC_REGIONS & set(co.get("regions") or []):
            continue
        if not 0 < (co.get("team_size") or 0) <= max_team:
            continue
        if (co.get("launched_at") or 0) < since:
            continue
        guesses = [str(co.get("slug") or "")]
        site = re.sub(r"^https?://(www\.)?", "", str(co.get("website") or "")).split("/")[0]
        guesses.append(site.split(".")[0])
        slugs = tuple(dict.fromkeys(g.lower() for g in guesses if g))
        if slugs:
            out.append(Candidate("", slugs, str(co.get("name") or ""), "yc"))
    return out


def _relevant(job: Job, rules: Rules) -> bool:
    """A job we'd want if it were new: posting age is ignored."""
    return (
        rules.title_ok(job.title) and rules.mode_ok(job.work_mode) and rules.location_ok(job.places)
    )


def board_matches(result: FetchResult, rules: Rules) -> dict[str, int]:
    """Wanted jobs per board, so a board's polling tier follows what it posts."""
    wanted = {j.job_id for j in result.jobs if _relevant(j, rules)}
    return {b: sum(i in wanted for i in p.job_ids) for b, p in result.boards.items()}


def read_board(source: Source, http: Http, slug: str, company: str) -> FetchResult:
    try:
        return source.fetch(http, {"boards": {slug: company}})
    except BoardsFailed as e:
        return e.result


@dataclass
class Tally:
    checked: int = 0
    added: int = 0
    rejected: int = 0

    def counts(self, found: dict[str, int]) -> str:
        where = ", ".join(f"{k} {v}" for k, v in found.items())
        return (
            f"candidates {sum(found.values())} ({where}) · checked {self.checked}"
            f" · added {self.added} · rejected {self.rejected}"
        )


def discover(
    client: SheetsClient,
    jobs_sheet_id: str,
    reg: Registry,
    http: Http,
    sources: dict[str, Source],
    rules: Rules,
    options: dict[str, Any],
    now: datetime,
) -> str:
    """Check new candidates within the call budget; returns the counts for the status row."""
    opt = {k: int(options.get(k, v)) for k, v in DEFAULTS.items()}
    finders: list[tuple[str, Callable[[], list[Candidate]]]] = [
        ("jobs", lambda: from_jobs_sheet(client, jobs_sheet_id, opt["jobs_days"])),
        ("hn", lambda: from_hn(http, opt["hn_months"])),
        ("yc", lambda: from_yc(http, opt["yc_max_team"], opt["yc_min_launch_year"])),
    ]
    found: dict[str, int] = {}
    candidates: list[Candidate] = []
    notes: list[str] = []
    for name, find in finders:
        try:
            got = [c for c in find() if not _known(reg, c, now)]
        except (HttpError, ValueError) as e:  # one source down never stops the others
            notes.append(f"{name} failed: {e}"[:120])
            continue
        found[name] = len(got)
        candidates.extend(got)

    tally = Tally()
    budget = opt["max_checks"]
    for c in _unique(candidates):
        if budget <= 0:
            break
        budget -= _check(c, reg, http, sources, rules, opt["max_open_jobs"], now, tally)
    return " · ".join([tally.counts(found), *notes])


def _known(reg: Registry, c: Candidate, now: datetime) -> bool:
    if c.ats:
        return reg.has(c.ats, c.slugs[0], now)
    return any(reg.has(a, s, now) for a in (*ATS, NO_ATS) for s in c.slugs)


def _unique(candidates: Iterable[Candidate]) -> Iterator[Candidate]:
    seen: set[tuple[str, tuple[str, ...]]] = set()
    for c in candidates:
        k = (c.ats, tuple(s.lower() for s in c.slugs))
        if k not in seen:
            seen.add(k)
            yield c


def _check(
    c: Candidate,
    reg: Registry,
    http: Http,
    sources: dict[str, Source],
    rules: Rules,
    max_open: int,
    now: datetime,
    tally: Tally,
) -> int:
    """Read the candidate's board; returns the calls spent."""
    tries = [(c.ats, s) for s in c.slugs] if c.ats else [(a, s) for s in c.slugs for a in ATS]
    calls = 0
    for ats, slug in tries:
        calls += 1
        result = read_board(sources[ats], http, slug, c.company)
        poll = result.boards.get(slug)
        if poll is None or poll.status == "error":
            return calls  # try again next run
        if poll.status == "gone":
            continue
        tally.checked += 1
        name = c.company or poll.name
        jobs = len(poll.job_ids)
        if jobs > max_open:
            reg.reject(ats, slug, c.source, f"{jobs} open jobs (limit {max_open})", now)
            tally.rejected += 1
            return calls
        reg.add(Company(ats, slug, name, "", True, c.source, stamp(now)))
        reg.record(ats, slug, "ok", jobs, board_matches(result, rules).get(slug, 0), now)
        tally.added += 1
        return calls
    tally.checked += 1
    tally.rejected += 1
    if c.ats:
        reg.reject(c.ats, c.slugs[0], c.source, "no such board", now)
    else:
        reg.reject(NO_ATS, c.slugs[0], c.source, "no board on " + "/".join(ATS), now)
    return calls
