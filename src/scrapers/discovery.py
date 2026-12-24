"""Finds new company boards on the hiring systems we read (architecture/company-discovery.md).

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

from scrapers.companies import ATS, GUESSED, NO_ATS, Company, Registry
from scrapers.core.clock import stamp
from scrapers.core.criteria import Rules
from scrapers.core.job import Job
from scrapers.core.sheets import SheetsClient
from scrapers.core.table import DATE_TAB, Header, a1, cell
from scrapers.http import Http, HttpError
from scrapers.sources import hn
from scrapers.sources.base import FetchResult, Source
from scrapers.sources.greenhouse import BoardsFailed
from scrapers.sources.paylocity import board_of

log = logging.getLogger(__name__)

SITE = "discovery"
OPTION_KEYS = frozenset(
    {"max_open_jobs", "max_checks", "jobs_days", "hn_months", "yc_max_team", "yc_min_launch_year"}
    | {"tsj_pages", "pages"}
)
DEFAULTS: dict[str, int] = {
    "max_open_jobs": 100,  # larger companies are already covered by the aggregators
    "max_checks": 300,  # board calls per run
    "jobs_days": 14,
    "hn_months": 12,
    "yc_max_team": 200,
    "yc_min_launch_year": 2022,
    "tsj_pages": 5,  # That Startup Job's US-remote list, 20 jobs a page, newest first
}
YC_HIRING = "https://yc-oss.github.io/api/companies/hiring.json"
YC_REGIONS = frozenset({"Remote", "Fully Remote"})
# The site's list filter is base64 of "loc=united states&wmrem=1" (US, remote).
# Public pages that link to portfolio companies' job boards (architecture/sites/*.md).
DEFAULT_PAGES = ("https://www.theimpactengine.com/jobs",)
TSJ_LIST = "https://www.thatstartupjob.com/list"
TSJ_US_REMOTE = "bG9jPXVuaXRlZCBzdGF0ZXMmd21yZW09MQ=="
_TSJ_CARD = re.compile(
    r'"href":"/job/[0-9a-f]{24}/[^"]*","children":\[\[.{0,300}?'
    r'"companyName":"(?P<name>[^"]*)","companyUrl":"(?P<url>[^"]*)"\}'
    r'.{0,800}?font-bold","children":"(?P<title>[^"]*)"',
    re.S,
)

# US-hosted boards only: the .eu hosts are separate APIs.
_LINK = re.compile(
    r"https?://(?:"
    r"(?:boards|job-boards)\.greenhouse\.io/(?:embed/job_board\?for=)?(?P<gh>[A-Za-z0-9_-]+)"
    r"|jobs\.lever\.co/(?P<lv>[A-Za-z0-9_.-]+)"
    r"|jobs\.ashbyhq\.com/(?P<ab>[A-Za-z0-9_.%-]+)"
    r"|(?P<jz>[A-Za-z0-9-]+)\.applytojob\.com"
    r"|recruiting\.paylocity\.com/[Rr]ecruiting/[Jj]obs/All/(?P<py>[0-9a-fA-F-]{36})"
    r")"
)
_PAYLOCITY_JOB = re.compile(
    r"https?://recruiting\.paylocity\.com/recruiting/jobs/details/\d+", re.I
)
MAX_PAYLOCITY_PAGES = 40  # job pages opened per run to learn their company's board
_GROUP_ATS = {
    "gh": "greenhouse",
    "lv": "lever",
    "ab": "ashby",
    "jz": "jazzhr",
    "py": "paylocity",
}
_NOT_BOARDS = frozenset({"embed", "v1", "api", "jobs", "www", "app"})


@dataclass(frozen=True)
class Candidate:
    ats: str  # "" when the board is a guess to try on each ATS
    slugs: tuple[str, ...]
    company: str
    source: str


def ats_links(text: str) -> Iterator[tuple[str, str]]:
    """(ats, board) for every company board link in `text`."""
    for m in _LINK.finditer(html.unescape(text)):
        for group, ats in _GROUP_ATS.items():
            slug = m.group(group)
            if slug:
                slug = unquote(slug).strip(" .")
                if slug and slug.lower() not in _NOT_BOARDS:
                    yield ats, slug


def from_jobs_sheet(
    client: SheetsClient, sheet_id: str, days: int, http: Http | None = None
) -> list[Candidate]:
    """Boards linked in the Jobs sheet; `http` also opens Paylocity jobs, whose links don't say."""
    tabs = sorted(t.title for t in client.tabs(sheet_id) if DATE_TAB.match(t.title))[-days:]
    out: list[Candidate] = []
    paylocity: dict[str, str] = {}
    for grid in client.get(sheet_id, [a1(t) for t in tabs]) if tabs else []:
        if not grid:
            continue
        header = Header(grid[0])
        cols = [header.find(n) for n in ("job_url", "apply_links")]
        company = header.find("company")
        for row in grid[1:]:
            links = " ".join(cell(row, c) for c in cols)
            for ats, slug in ats_links(links):
                out.append(Candidate(ats, (slug,), cell(row, company), "jobs"))
            for m in _PAYLOCITY_JOB.finditer(links):
                paylocity.setdefault(m.group(0), cell(row, company))
    if http:
        for url, name in list(paylocity.items())[-MAX_PAYLOCITY_PAGES:]:  # newest tabs last
            try:
                board = board_of(http.get_text(url))
            except HttpError:
                continue
            if board:
                out.append(Candidate("paylocity", (board,), name, "jobs"))
    return out


def from_hn(http: Http, months: int) -> list[Candidate]:
    out: list[Candidate] = []
    for thread in hn.threads(http, months):
        for post in hn.posts(http, thread.get("objectID")):
            text = str(post.get("text") or "")
            fields = hn.header_fields(text)
            company = fields[0] if fields else ""
            for ats, slug in ats_links(text):
                out.append(Candidate(ats, (slug,), company[:80], "hn"))
    return out


def _guesses(*names: str) -> tuple[str, ...]:
    """Board-name guesses: a slug or name, and the website's first label."""
    out = []
    for n in names:
        n = re.sub(r"^https?://(www\.)?", "", n).split("/")[0].split(".")[0]
        out.append(re.sub(r"[^a-z0-9-]", "", n.lower().replace(" ", "")))
    return tuple(dict.fromkeys(g for g in out if g))


def from_tsj(http: Http, pages: int, rules: Rules) -> list[Candidate]:
    """Companies with a matching title on That Startup Job (its jobs copy their ATS boards)."""
    out: list[Candidate] = []
    for page in range(1, pages + 1):
        params = {"f": TSJ_US_REMOTE} | ({"page": str(page)} if page > 1 else {})
        page_html = str(http.get_text(TSJ_LIST, params)).replace('\\"', '"')
        cards = list(_TSJ_CARD.finditer(page_html))
        if not cards:
            break
        for m in cards:
            if rules.title_ok(m["title"]) and (slugs := _guesses(m["name"], m["url"])):
                out.append(Candidate("", slugs, m["name"], "tsj"))
    return out


def from_pages(http: Http, urls: Iterable[str]) -> list[Candidate]:
    """Company boards linked from each page."""
    out: list[Candidate] = []
    for url in urls:
        for ats, slug in ats_links(http.get_text(url)):
            out.append(Candidate(ats, (slug,), slug, "pages"))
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
        if slugs := _guesses(str(co.get("slug") or ""), str(co.get("website") or "")):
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
    pages = options.get("pages", DEFAULT_PAGES)
    if not isinstance(pages, list | tuple) or not all(isinstance(p, str) for p in pages):
        raise ValueError("discovery pages must be a list of URLs")
    finders: list[tuple[str, Callable[[], list[Candidate]]]] = [
        (
            "jobs",
            lambda: from_jobs_sheet(
                client, jobs_sheet_id, opt["jobs_days"], http if "paylocity" in sources else None
            ),
        ),
        ("hn", lambda: from_hn(http, opt["hn_months"])),
        ("yc", lambda: from_yc(http, opt["yc_max_team"], opt["yc_min_launch_year"])),
        ("tsj", lambda: from_tsj(http, opt["tsj_pages"], rules)),
        ("pages", lambda: from_pages(http, pages)),
    ]
    found: dict[str, int] = {}
    candidates: list[Candidate] = []
    notes: list[str] = []
    for name, find in finders:
        try:
            got = [c for c in find() if (not c.ats or c.ats in sources) and not _known(reg, c, now)]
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
    tries = [(c.ats, s) for s in c.slugs] if c.ats else [(a, s) for s in c.slugs for a in GUESSED]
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
        reg.reject(NO_ATS, c.slugs[0], c.source, "no board on " + "/".join(GUESSED), now)
    return calls
