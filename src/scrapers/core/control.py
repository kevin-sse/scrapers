"""The Jobs sheet's `Scrapers` tab: one row per site, settings and status (jobs-sheet.md).

Settings columns (`enabled`, `interval_hours`, `criteria`, …) are yours; each
service writes only the status columns of its own rows.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime, timedelta

from scrapers.core.sheets import SheetsClient
from scrapers.core.table import Header, a1, cell

SCRAPERS_TAB = "Scrapers"
DEFAULT_ROW = "_default"
TRUE_VALUES = {"true", "yes", "1", "on"}
PACE_COLUMNS = ("new_per_day", "measured_h", "window_h", "suggested_interval_h")
STATUS_COLUMNS = (
    "status",
    "last_run_at",
    "last_tab",
    "last_counts",
    "last_error",
    "searches",  # what each title search found (scrapers)
    *PACE_COLUMNS,
)
# Written by the merger and the timer; with STATUS_COLUMNS, the only cells services write.
TRACKING_COLUMNS = (
    "next_run_at",
    "last_started_at",
    "merged_through",
    "jobs",  # Jobs rows that list the site (merger)
    "unique_jobs",  # of those, rows no other site found (merger)
)
WRITABLE = frozenset(STATUS_COLUMNS + TRACKING_COLUMNS)
DEFAULT_INTERVAL_H = 6.0  # a blank interval_hours cell
EARLY_MAX_H = 0.5  # how early a site may run, so sites due close together share one run


def parse_interval(text: str) -> float:
    """Hours from the `interval_hours` cell; blank or unreadable means the default."""
    try:
        value = float((text or "").strip())
    except ValueError:
        return DEFAULT_INTERVAL_H
    return value if value > 0 else DEFAULT_INTERVAL_H


def early_by(interval_h: float) -> timedelta:
    return timedelta(hours=min(EARLY_MAX_H, interval_h / 4))


def is_due(last_fetch: datetime | None, interval_h: float, now: datetime) -> bool:
    """The Apps Script timer uses the same rule (merger repo, trigger/Code.gs)."""
    if last_fetch is None:
        return True
    return now >= last_fetch + timedelta(hours=interval_h) - early_by(interval_h)


@dataclass(frozen=True)
class SiteRow:
    site: str
    scraper: str
    enabled: bool
    sheet: str
    criteria: str
    row_number: int  # 1-based sheet row
    values: dict[str, str]

    @property
    def interval_hours(self) -> float:
        return parse_interval(self.values.get("interval_hours", ""))


@dataclass(frozen=True)
class ScrapersTab:
    header: Header
    rows: list[SiteRow]
    default_criteria: str

    def for_scraper(self, scraper: str) -> list[SiteRow]:
        return [r for r in self.rows if r.scraper == scraper]


def read_scrapers_tab(client: SheetsClient, jobs_sheet_id: str) -> ScrapersTab:
    (grid,) = client.get(jobs_sheet_id, [a1(SCRAPERS_TAB)])
    if not grid:
        raise RuntimeError("Scrapers tab is empty")
    header = Header(grid[0])
    if header.find("site") is None:
        raise RuntimeError("Scrapers tab has no `site` header")
    rows: list[SiteRow] = []
    default = ""
    for i, row in enumerate(grid[1:], start=2):
        site = cell(row, header.find("site")).strip()
        if not site:
            continue
        if site == DEFAULT_ROW:
            default = cell(row, header.find("criteria"))
            continue
        rows.append(
            SiteRow(
                site=site,
                scraper=cell(row, header.find("scraper")).strip(),
                enabled=cell(row, header.find("enabled")).strip().lower() in TRUE_VALUES,
                sheet=cell(row, header.find("sheet")).strip(),
                criteria=cell(row, header.find("criteria")),
                row_number=i,
                values=header.as_dict(row),
            )
        )
    return ScrapersTab(header, rows, default)


def sheet_id_from_url(url: str) -> str | None:
    """Spreadsheet id from a docs.google.com URL (or a bare id)."""
    url = url.strip()
    if "/d/" in url:
        part = url.split("/d/", 1)[1]
        return part.split("/", 1)[0] or None
    return url or None


def write_site_status(
    client: SheetsClient, jobs_sheet_id: str, updates: Mapping[str, Mapping[str, str]]
) -> int:
    """Write status cells of the named sites' rows; returns cells written.

    Re-reads the tab first, so rows you moved or sorted are still found by `site`.
    Columns the tab lacks are added at its right edge. Only status and tracking
    columns are ever written; your settings columns are never touched.
    """
    if not updates:
        return 0
    (grid,) = client.get(jobs_sheet_id, [a1(SCRAPERS_TAB)])
    header = Header(grid[0] if grid else [])
    used = [n for n in STATUS_COLUMNS + TRACKING_COLUMNS if any(n in v for v in updates.values())]
    missing = header.missing(used)
    if missing:
        tab_id = {t.title: t.sheet_id for t in client.tabs(jobs_sheet_id)}[SCRAPERS_TAB]
        for name in missing:
            client.insert_header_column(jobs_sheet_id, tab_id, len(header.cells), name)
            header = Header([*header.cells, name])
    site_col = header.find("site")
    rows = {cell(r, site_col).strip(): i for i, r in enumerate(grid[1:], start=2)}
    data = []
    for site, values in updates.items():
        row = rows.get(site)
        if row is None:
            continue  # the row was deleted during the run
        for name, value in values.items():
            col = header.find(name)
            if col is not None and name in WRITABLE:
                data.append((a1(SCRAPERS_TAB, row, col), [[value]]))
    client.update(jobs_sheet_id, data, "RAW")
    return len(data)
