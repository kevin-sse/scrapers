"""The companies polled on the hiring systems in `ATS` (architecture/company-discovery.md).

Three tabs in this scraper's own sheet, split by who writes them:

- `_companies` (yours): one row per company board. Discovery only appends; set `enabled`
  to FALSE to stop polling one.
- `_company_state` (the scraper's): how each board did when last polled; rewritten whole
  at the end of a run, so sorting `_companies` mid-run can't misplace anything.
- `_rejected`: boards discovery checked and turned down, with the reason.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import datetime, timedelta

from scrapers.core.clock import parse_stamp, stamp
from scrapers.core.sheets import SheetsClient
from scrapers.core.table import Header, a1

COMPANIES, STATE, REJECTED = "_companies", "_company_state", "_rejected"
COMPANIES_HEADER = ["ats", "slug", "region", "company", "enabled", "source", "added_at"]
STATE_HEADER = [
    "ats",
    "slug",
    "tier",
    "last_polled_at",
    "last_match_at",
    "jobs",
    "matches",
    "fails",
]
REJECTED_HEADER = ["ats", "slug", "source", "checked_at", "reason"]
GUESSED = ("greenhouse", "lever", "ashby")  # systems whose board names can be guessed
ATS = (*GUESSED, "jazzhr", "paylocity")
NO_ATS = "none"  # a rejection for a company with no board on any guessed system

# How often a board is polled, by what its last poll found (company-discovery.md §4.1).
HOT, WARM, COLD, DEAD = "hot", "warm", "cold", "dead"
INTERVAL = {HOT: timedelta(0), WARM: timedelta(hours=24), COLD: timedelta(days=7)}
DEAD_RECHECK = timedelta(days=90)
DEAD_AFTER_404S = 3
LATE_START = timedelta(hours=2)  # absorbs late runs, so a 24 h board isn't skipped for minutes


def key(ats: str, slug: str) -> tuple[str, str]:
    """Greenhouse and Ashby ignore a board name's case; Lever doesn't, but one company
    never has two boards that differ only by case."""
    return ats, slug.strip().lower()


@dataclass
class Company:
    ats: str
    slug: str
    company: str = ""
    region: str = ""
    enabled: bool = True
    source: str = ""
    added_at: str = ""


@dataclass
class State:
    tier: str = ""
    last_polled_at: datetime | None = None
    last_match_at: datetime | None = None
    jobs: int = 0
    matches: int = 0
    fails: int = 0

    def due(self, now: datetime) -> bool:
        if self.last_polled_at is None:
            return True
        if self.tier == DEAD:
            return now - self.last_polled_at >= DEAD_RECHECK
        return now - self.last_polled_at >= INTERVAL.get(self.tier, timedelta(0)) - LATE_START


@dataclass
class Registry:
    companies: dict[tuple[str, str], Company] = field(default_factory=dict)
    state: dict[tuple[str, str], State] = field(default_factory=dict)
    rejected: dict[tuple[str, str], datetime | None] = field(default_factory=dict)
    new_companies: list[Company] = field(default_factory=list)
    new_rejected: list[list[str]] = field(default_factory=list)
    polled: bool = False

    def due(self, ats: str, now: datetime, budget: int) -> list[Company]:
        """Boards to poll now: hot ones first, then the longest waiting, up to `budget`."""
        due = [
            c
            for k, c in self.companies.items()
            if c.ats == ats and c.enabled and self.state.setdefault(k, State()).due(now)
        ]

        def order(c: Company) -> tuple[int, datetime]:
            s = self.state[key(c.ats, c.slug)]
            oldest = s.last_polled_at or datetime.min.replace(tzinfo=now.tzinfo)
            return (0 if s.tier == HOT else 1, oldest)

        return sorted(due, key=order)[:budget]

    def record(
        self, ats: str, slug: str, status: str, jobs: int, matches: int, now: datetime
    ) -> None:
        s = self.state.setdefault(key(ats, slug), State())
        self.polled = True
        if status == "error":
            return  # timeouts, 429 and 5xx never count against a board
        s.last_polled_at = now
        if status == "gone":
            s.fails += 1
            if s.fails >= DEAD_AFTER_404S:
                s.tier = DEAD
            return
        s.fails, s.jobs, s.matches = 0, jobs, matches
        if matches:
            s.last_match_at = now
        s.tier = HOT if matches else WARM if jobs else COLD

    def has(self, ats: str, slug: str, now: datetime) -> bool:
        """Known already: listed, or rejected less than 90 days ago."""
        k = key(ats, slug)
        if k in self.companies:
            return True
        when = self.rejected.get(k, ...)
        if when is ...:
            return False
        return when is None or now - when < DEAD_RECHECK

    def add(self, company: Company) -> None:
        k = key(company.ats, company.slug)
        if k not in self.companies:
            self.companies[k] = company
            self.new_companies.append(company)

    def reject(self, ats: str, slug: str, source: str, reason: str, now: datetime) -> None:
        self.rejected[key(ats, slug)] = now
        self.new_rejected.append([ats, slug, source, stamp(now), reason])


def _cell(values: dict[str, str], name: str) -> str:
    return values.get(name, "").strip()


def _tabs(client: SheetsClient, sheet_id: str) -> set[str]:
    have = {t.title for t in client.tabs(sheet_id)}
    for title, header in (
        (COMPANIES, COMPANIES_HEADER),
        (STATE, STATE_HEADER),
        (REJECTED, REJECTED_HEADER),
    ):
        if title not in have:
            client.add_tab(sheet_id, title, header)
            have.add(title)
    return have


def load(client: SheetsClient, sheet_id: str) -> Registry:
    _tabs(client, sheet_id)
    grids = client.get(sheet_id, [a1(COMPANIES), a1(STATE), a1(REJECTED)])
    reg = Registry()
    for grid, fill in zip(grids, (_companies, _state, _rejected), strict=True):
        if grid:
            header = Header(grid[0])
            for row in grid[1:]:
                fill(reg, header.as_dict(row))
    return reg


def _companies(reg: Registry, v: dict[str, str]) -> None:
    ats, slug = _cell(v, "ats").lower(), _cell(v, "slug")
    if ats in ATS and slug:
        reg.companies.setdefault(
            key(ats, slug),
            Company(
                ats,
                slug,
                _cell(v, "company"),
                _cell(v, "region"),
                _cell(v, "enabled").upper() != "FALSE",
                _cell(v, "source"),
                _cell(v, "added_at"),
            ),
        )


def _int(text: str) -> int:
    try:
        return int(text)
    except ValueError:
        return 0


def _state(reg: Registry, v: dict[str, str]) -> None:
    ats, slug = _cell(v, "ats").lower(), _cell(v, "slug")
    if ats in ATS and slug:
        reg.state[key(ats, slug)] = State(
            _cell(v, "tier"),
            parse_stamp(_cell(v, "last_polled_at")),
            parse_stamp(_cell(v, "last_match_at")),
            _int(_cell(v, "jobs")),
            _int(_cell(v, "matches")),
            _int(_cell(v, "fails")),
        )


def _rejected(reg: Registry, v: dict[str, str]) -> None:
    ats, slug = _cell(v, "ats").lower(), _cell(v, "slug")
    if (ats in ATS or ats == NO_ATS) and slug:
        when = parse_stamp(_cell(v, "checked_at"))
        prev = reg.rejected.get(key(ats, slug))
        if prev is None or (when and when > prev):
            reg.rejected[key(ats, slug)] = when


def _text(value: str) -> str:
    return "'" + value if value else ""  # keeps names like "true" or "1e5" as text


def _listed(client: SheetsClient, sheet_id: str, title: str) -> set[tuple[str, str]]:
    """Boards already in a tab, read again just before appending."""
    grid = client.get(sheet_id, [a1(title)])[0]
    if not grid:
        return set()
    header = Header(grid[0])
    return {
        key(_cell(v, "ats").lower(), _cell(v, "slug"))
        for v in (header.as_dict(r) for r in grid[1:])
    }


def save(client: SheetsClient, sheet_id: str, reg: Registry) -> None:
    """Append new companies and rejections; rewrite the state tab when anything was polled.

    Appends skip boards another run added since this one loaded, so overlapping runs
    never list a board twice.
    """
    if reg.new_companies:
        there = _listed(client, sheet_id, COMPANIES)
        rows = [
            [c.ats, _text(c.slug), c.region, _text(c.company), "TRUE", c.source, _text(c.added_at)]
            for c in reg.new_companies
            if key(c.ats, c.slug) not in there
        ]
        if rows:
            client.append(sheet_id, COMPANIES, rows, "USER_ENTERED")
        reg.new_companies.clear()
    if reg.new_rejected:
        there = _listed(client, sheet_id, REJECTED)
        rows = [
            [r[0], _text(r[1]), r[2], _text(r[3]), r[4]]
            for r in reg.new_rejected
            if key(r[0], r[1]) not in there
        ]
        if rows:
            client.append(sheet_id, REJECTED, rows, "USER_ENTERED")
        reg.new_rejected.clear()
    if reg.polled:
        client.clear(sheet_id, [a1(STATE, row=2, row2=100_000)])
        client.append(sheet_id, STATE, list(_state_rows(reg)), "USER_ENTERED")
        reg.polled = False


def _state_rows(reg: Registry) -> Iterable[list[str]]:
    for k, s in sorted(reg.state.items()):
        c = reg.companies.get(k)
        if c is None or s.last_polled_at is None:
            continue
        yield [
            c.ats,
            _text(c.slug),
            s.tier,
            _text(stamp(s.last_polled_at)),
            _text(stamp(s.last_match_at)) if s.last_match_at else "",
            str(s.jobs),
            str(s.matches),
            str(s.fails),
        ]
