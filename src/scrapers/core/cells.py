"""Cell values for USER_ENTERED writes (scraper-contract.md, "Columns").

With USER_ENTERED, Sheets parses what it's given as if typed: "2026-11-24"
becomes a date and "150000" a number. Every non-formula cell is therefore
written with a leading "'", which keeps it as text (the "'" isn't stored).
RAW writes never need it.
"""

from __future__ import annotations

import re

_HYPERLINK = re.compile(r'^=HYPERLINK\("((?:[^"]|"")*)"\s*[,;]\s*"((?:[^"]|"")*)"\)$', re.I)


def text(value: str) -> str:
    """A plain-text cell for a USER_ENTERED write."""
    return "'" + value if value else ""


def _quote(value: str) -> str:
    return value.replace('"', '""')


def hyperlink(url: str | None, label: str) -> str:
    """A clickable cell; plain text when there is no URL."""
    if not url:
        return text(label)
    # A formula string is limited to 50,000 chars; labels and URLs are far below that.
    return f'=HYPERLINK("{_quote(url)}", "{_quote(label)}")'


def parse_hyperlink(cell: str) -> tuple[str, str] | None:
    """(url, label) from a HYPERLINK formula read with FORMULA rendering."""
    m = _HYPERLINK.match(cell.strip())
    if not m:
        return None
    return m.group(1).replace('""', '"'), m.group(2).replace('""', '"')
