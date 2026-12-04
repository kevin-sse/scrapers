"""The Jobs sheet's `Scrapers` tab: one row per site (jobs-sheet.md)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta

from scrapers.core.sheets import SheetsClient
from scrapers.core.table import Header, a1, cell

SCRAPERS_TAB = "Scrapers"
DEFAULT_ROW = "_default"
TRUE_VALUES = {"true", "yes", "1", "on"}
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
