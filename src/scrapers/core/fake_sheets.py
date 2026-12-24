"""In-memory SheetsClient for tests. Understands the A1 forms `table.a1` builds."""

from __future__ import annotations

import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field

from scrapers.core.cells import parse_hyperlink
from scrapers.core.sheets import InputOption, Render, SheetsError, TabInfo
from scrapers.core.table import col_index

_RANGE = re.compile(r"^'((?:[^']|'')*)'(?:!(.*))?$")


@dataclass
class FakeTab:
    title: str
    sheet_id: int
    grid: list[list[str]] = field(default_factory=list)
    hidden: bool = False
    hidden_columns: list[str] = field(default_factory=list)


def _parse(range_: str) -> tuple[str, int | None, int | None, int | None, int | None]:
    """→ (tab, row1, col1, row2, col2); rows 1-based, cols 0-based, None = open."""
    m = _RANGE.match(range_)
    if not m:
        raise SheetsError(400, f"Unable to parse range: {range_}")
    tab = m.group(1).replace("''", "'")
    ref = m.group(2)
    if not ref:
        return tab, None, None, None, None
    parts = ref.split(":")
    cells = [re.fullmatch(r"([A-Z]*)(\d*)", p) for p in parts]
    if not all(cells):
        raise SheetsError(400, f"Unable to parse range: {range_}")
    c1 = cells[0]
    c2 = cells[-1]
    assert c1 is not None and c2 is not None
    col1 = col_index(c1.group(1)) if c1.group(1) else None
    row1 = int(c1.group(2)) if c1.group(2) else None
    col2 = col_index(c2.group(1)) if c2.group(1) else None
    row2 = int(c2.group(2)) if c2.group(2) else None
    if len(parts) == 1:
        row2, col2 = row1, col1
    return tab, row1, col1, row2, col2


class FakeSheets:
    def __init__(self) -> None:
        self.books: dict[str, dict[str, FakeTab]] = {}
        self._next_id = 100
        self.calls: list[str] = []
        # Test hooks: called before an operation; may mutate the fake or raise.
        self.before_append: Callable[[str, str], None] | None = None
        self.before_update: Callable[[str, list[str]], None] | None = None
        self.after_update: Callable[[str, list[str]], None] | None = None
        self.before_delete: Callable[[str, int], None] | None = None

    # -- test helpers ---------------------------------------------------------
    def book(self, spreadsheet_id: str) -> dict[str, FakeTab]:
        return self.books.setdefault(spreadsheet_id, {})

    def put_tab(
        self, spreadsheet_id: str, title: str, grid: list[list[str]], hidden: bool = False
    ) -> None:
        self._next_id += 1
        self.book(spreadsheet_id)[title] = FakeTab(
            title, self._next_id, [list(r) for r in grid], hidden
        )

    def grid(self, spreadsheet_id: str, title: str) -> list[list[str]]:
        return self.book(spreadsheet_id)[title].grid

    def _tab(self, spreadsheet_id: str, title: str) -> FakeTab:
        try:
            return self.book(spreadsheet_id)[title]
        except KeyError:
            raise SheetsError(400, f"Unable to parse range: '{title}'") from None

    # -- SheetsClient ---------------------------------------------------------
    def tabs(self, spreadsheet_id: str) -> list[TabInfo]:
        self.calls.append("tabs")
        return [
            TabInfo(
                t.title,
                t.sheet_id,
                max(len(t.grid), 1000),
                max((len(r) for r in t.grid), default=26),
                t.hidden,
            )
            for t in self.book(spreadsheet_id).values()
        ]

    def get(
        self, spreadsheet_id: str, ranges: Sequence[str], render: Render = "FORMATTED_VALUE"
    ) -> list[list[list[str]]]:
        self.calls.append("get")
        out = []
        for r in ranges:
            title, row1, col1, row2, col2 = _parse(r)
            grid = self._tab(spreadsheet_id, title).grid
            rs = (row1 or 1) - 1
            re_ = row2 if row2 is not None else len(grid)
            block = []
            for row in grid[rs:re_]:
                cs = col1 or 0
                ce = (col2 + 1) if col2 is not None else len(row)
                vals = [self._render(v, render) for v in row[cs:ce]]
                while vals and vals[-1] == "":
                    vals.pop()
                block.append(vals)
            while block and not block[-1]:
                block.pop()
            out.append(block)
        return out

    @staticmethod
    def _render(value: str, render: Render) -> str:
        if render == "FORMULA":
            return value
        link = parse_hyperlink(value)
        return link[1] if link else value

    @staticmethod
    def _store(value: str, option: InputOption) -> str:
        if option == "USER_ENTERED" and value.startswith("'"):
            return value[1:]
        return value

    def append(
        self, spreadsheet_id: str, tab: str, rows: Sequence[Sequence[str]], option: InputOption
    ) -> None:
        self.calls.append("append")
        if self.before_append:
            self.before_append(spreadsheet_id, tab)
        grid = self._tab(spreadsheet_id, tab).grid
        last = len(grid)
        while last > 0 and not any(grid[last - 1]):
            last -= 1
        del grid[last:]
        for row in rows:
            grid.append([self._store(v, option) for v in row])

    def update(
        self,
        spreadsheet_id: str,
        data: Sequence[tuple[str, Sequence[Sequence[str]]]],
        option: InputOption,
    ) -> None:
        self.calls.append("update")
        ranges = [r for r, _ in data]
        if self.before_update:
            self.before_update(spreadsheet_id, ranges)
        for r, values in data:
            title, row1, col1, _, _ = _parse(r)
            grid = self._tab(spreadsheet_id, title).grid
            for dr, vals in enumerate(values):
                ri = (row1 or 1) - 1 + dr
                while len(grid) <= ri:
                    grid.append([])
                row = grid[ri]
                for dc, v in enumerate(vals):
                    ci = (col1 or 0) + dc
                    while len(row) <= ci:
                        row.append("")
                    row[ci] = self._store(v, option)
        if self.after_update:
            self.after_update(spreadsheet_id, ranges)

    def clear(self, spreadsheet_id: str, ranges: Sequence[str]) -> None:
        self.calls.append("clear")
        for r in ranges:
            title, row1, col1, row2, col2 = _parse(r)
            grid = self._tab(spreadsheet_id, title).grid
            for ri in range((row1 or 1) - 1, row2 if row2 is not None else len(grid)):
                if ri < len(grid):
                    row = grid[ri]
                    end = (col2 + 1) if col2 is not None else len(row)
                    for ci in range(col1 or 0, min(end, len(row))):
                        row[ci] = ""

    def delete_row(self, spreadsheet_id: str, sheet_id: int, row: int) -> None:
        self.calls.append("delete_row")
        if self.before_delete:
            self.before_delete(spreadsheet_id, row)
        tab = next(t for t in self.book(spreadsheet_id).values() if t.sheet_id == sheet_id)
        del tab.grid[row - 1]

    def add_tab(
        self, spreadsheet_id: str, title: str, header: Sequence[str], hidden: bool = False
    ) -> None:
        self.calls.append("add_tab")
        if title in self.book(spreadsheet_id):
            raise SheetsError(400, f'A sheet with the name "{title}" already exists.')
        self.put_tab(spreadsheet_id, title, [list(header)], hidden)

    def insert_header_column(
        self, spreadsheet_id: str, sheet_id: int, index: int, name: str, hidden: bool = False
    ) -> None:
        self.calls.append("insert_header_column")
        for t in self.book(spreadsheet_id).values():
            if t.sheet_id == sheet_id:
                for i, row in enumerate(t.grid):
                    while len(row) < index:
                        row.append("")
                    row.insert(index, name if i == 0 else "")
                if hidden:
                    t.hidden_columns.append(name)
                return
        raise SheetsError(400, "no such sheet")
