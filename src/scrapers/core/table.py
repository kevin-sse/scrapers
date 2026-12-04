"""Header-by-name access to sheet tabs and A1 range helpers."""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping, Sequence

DATE_TAB = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def quote_tab(title: str) -> str:
    return "'" + title.replace("'", "''") + "'"


def col_letter(index: int) -> str:
    """0-based column index → letters (0 → A, 26 → AA)."""
    letters = ""
    n = index + 1
    while n:
        n, rem = divmod(n - 1, 26)
        letters = chr(65 + rem) + letters
    return letters


def col_index(letters: str) -> int:
    n = 0
    for ch in letters.upper():
        n = n * 26 + (ord(ch) - 64)
    return n - 1


def a1(
    tab: str,
    row: int | None = None,
    col: int | None = None,
    row2: int | None = None,
    col2: int | None = None,
) -> str:
    """Range in A1 notation. Rows are 1-based, columns 0-based.

    a1(t, row=1) → whole row 1; a1(t, col=2) → whole column C;
    a1(t, 5, 2) → C5; a1(t, 5, 2, 5, 3) → C5:D5.
    """
    q = quote_tab(tab)
    if col is None and row is not None:
        return f"{q}!{row}:{row2 or row}"
    if row is None and col is not None:
        c1, c2 = col_letter(col), col_letter(col2 if col2 is not None else col)
        return f"{q}!{c1}:{c2}"
    if row is not None and col is not None:
        start = f"{col_letter(col)}{row}"
        if row2 is None and col2 is None:
            return f"{q}!{start}"
        end = f"{col_letter(col2 if col2 is not None else col)}{row2 or row}"
        return f"{q}!{start}:{end}"
    return q


def norm_header(name: str) -> str:
    return name.strip().lower()


class Header:
    """A tab's header row; columns are found by name (trimmed, case ignored)."""

    def __init__(self, cells: Sequence[str]) -> None:
        self.cells = list(cells)
        self._index: dict[str, int] = {}
        for i, cell in enumerate(self.cells):
            key = norm_header(cell)
            if key and key not in self._index:  # leftmost wins
                self._index[key] = i

    def find(self, *names: str) -> int | None:
        for name in names:
            i = self._index.get(norm_header(name))
            if i is not None:
                return i
        return None

    def has(self, name: str) -> bool:
        return self.find(name) is not None

    def names_with_prefix(self, prefix: str) -> list[tuple[str, int]]:
        p = prefix.lower()
        return [(c, i) for i, c in enumerate(self.cells) if norm_header(c).startswith(p)]

    def missing(self, names: Iterable[str]) -> list[str]:
        return [n for n in names if not self.has(n)]

    def row_from(self, values: Mapping[str, str]) -> list[str]:
        """A row with each value under its header; columns not given stay blank."""
        width = max((i for i in self._index.values()), default=-1) + 1
        width = max(width, len(self.cells))
        row = [""] * width
        for name, value in values.items():
            i = self.find(name)
            if i is not None:
                row[i] = value
        while row and row[-1] == "":
            row.pop()
        return row

    def as_dict(self, row: Sequence[str]) -> dict[str, str]:
        out: dict[str, str] = {}
        for key, i in self._index.items():
            out[key] = row[i] if i < len(row) else ""
        return out


def cell(row: Sequence[str], index: int | None) -> str:
    if index is None or index >= len(row):
        return ""
    return row[index]
