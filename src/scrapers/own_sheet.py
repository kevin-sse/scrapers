"""The scraper's own spreadsheet: date tabs and the `_status` tab."""

from __future__ import annotations

import logging
from collections.abc import Mapping, Sequence

from scrapers.core.job import CONTRACT_HEADER
from scrapers.core.sheets import SheetsClient, SheetsError, TabInfo
from scrapers.core.table import DATE_TAB, Header, a1, cell

log = logging.getLogger(__name__)

STATUS_TAB = "_status"
PACE_COLUMNS = ("new_per_day", "measured_h", "window_h", "suggested_interval_h")
STATUS_HEADER = [
    "site",
    "status",
    "last_run_at",
    "last_tab",
    "last_counts",
    "last_error",
    *PACE_COLUMNS,
]


class OwnSheet:
    def __init__(self, client: SheetsClient, sheet_id: str) -> None:
        self.client = client
        self.sheet_id = sheet_id
        self._tabs: dict[str, TabInfo] = {}
        self.refresh_tabs()

    def refresh_tabs(self) -> None:
        self._tabs = {t.title: t for t in self.client.tabs(self.sheet_id)}

    def date_tabs(self) -> list[str]:
        return sorted(t for t in self._tabs if DATE_TAB.match(t))

    def _headers(self, tabs: Sequence[str]) -> dict[str, Header]:
        grids = self.client.get(self.sheet_id, [a1(t, row=1) for t in tabs])
        return {t: Header(g[0] if g else []) for t, g in zip(tabs, grids, strict=True)}

    def ids_in(self, tabs: Sequence[str]) -> dict[str, set[str]]:
        """job_id values per tab (a tab without a job_id header gives an empty set)."""
        headers = self._headers(tabs)
        wanted = [(t, h.find("job_id")) for t, h in headers.items()]
        with_col = [(t, i) for t, i in wanted if i is not None]
        grids = self.client.get(self.sheet_id, [a1(t, col=i) for t, i in with_col])
        out: dict[str, set[str]] = {t: set() for t in tabs}
        for (t, _), grid in zip(with_col, grids, strict=True):
            out[t] = {r[0].strip() for r in grid[1:] if r and r[0].strip()}
        return out

    def load_seen(self) -> set[str]:
        seen: set[str] = set()
        for ids in self.ids_in(self.date_tabs()).values():
            seen |= ids
        return seen

    def ensure_date_tab(self, title: str) -> Header:
        if title not in self._tabs:
            self.client.add_tab(self.sheet_id, title, CONTRACT_HEADER)
            self.refresh_tabs()
            return Header(CONTRACT_HEADER)
        header = self._headers([title])[title]
        missing = header.missing(CONTRACT_HEADER)
        for name in missing:
            self.client.insert_header_column(
                self.sheet_id, self._tabs[title].sheet_id, len(header.cells), name
            )
            header = Header([*header.cells, name])
        return header

    def append_rows(self, title: str, rows: Sequence[tuple[str, Mapping[str, str]]]) -> int:
        """Append (job_id, cells) rows; safe to retry after a timeout. Returns rows added."""
        if not rows:
            return 0
        header = self.ensure_date_tab(title)
        values = [header.row_from(cells) for _, cells in rows]
        try:
            self.client.append(self.sheet_id, title, values, "USER_ENTERED")
            return len(rows)
        except SheetsError as e:
            log.warning("append to %s failed (%s); re-reading ids before retry", title, e)
        # A failed or timed-out append may still have written: only add what's missing.
        present = self.ids_in([title])[title]
        missing = [(jid, header.row_from(c)) for jid, c in rows if jid not in present]
        if missing:
            self.client.append(self.sheet_id, title, [v for _, v in missing], "USER_ENTERED")
        return len(rows)

    # -- _status ---------------------------------------------------------------
    def read_status(self) -> dict[str, dict[str, str]]:
        if STATUS_TAB not in self._tabs:
            return {}
        (grid,) = self.client.get(self.sheet_id, [a1(STATUS_TAB)])
        if not grid:
            return {}
        header = Header(grid[0])
        out = {}
        for row in grid[1:]:
            site = cell(row, header.find("site")).strip()
            if site:
                out[site] = header.as_dict(row)
        return out

    def write_status(self, site: str, values: Mapping[str, str]) -> None:
        if STATUS_TAB not in self._tabs:
            self.client.add_tab(self.sheet_id, STATUS_TAB, STATUS_HEADER)
            self.refresh_tabs()
        (grid,) = self.client.get(self.sheet_id, [a1(STATUS_TAB)])
        header = Header(grid[0] if grid else STATUS_HEADER)
        missing = header.missing(STATUS_HEADER) if grid else []
        if missing:
            tabs = {t.title: t.sheet_id for t in self.client.tabs(self.sheet_id)}
            tab_id = tabs[STATUS_TAB]
            for name in missing:
                self.client.insert_header_column(self.sheet_id, tab_id, len(header.cells), name)
                header = Header([*header.cells, name])
        row = header.row_from({"site": site, **values})
        for i, existing in enumerate(grid[1:], start=2):
            if cell(existing, header.find("site")).strip() == site:
                self.client.update(self.sheet_id, [(a1(STATUS_TAB, row=i), [row])], "RAW")
                return
        self.client.append(self.sheet_id, STATUS_TAB, [row], "RAW")
