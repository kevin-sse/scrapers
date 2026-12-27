"""What each title search found, and a warning when one stops working.

See architecture/sources.md, "Title searches". The `searches` cell of a site's row holds
`fullstack: 20 found, 14 fit, usual 12.5` per title, joined by ` · `. "Fit" counts the
titles our own rules accept, so a site that starts ignoring the search text shows up too.
"""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence

from scrapers.core.criteria import Rules

SEPARATOR = " · "
WEIGHT = 0.2  # share of the newest run in `usual`
WARN_FROM = 5.0  # below this, a run without a fitting job is nothing special
_USUAL = re.compile(r"^(.*): .*\busual (\d+(?:\.\d+)?)$")


def _usual(cell: str) -> dict[str, float]:
    found = (_USUAL.match(part) for part in cell.split(SEPARATOR))
    return {m[1]: float(m[2]) for m in found if m}


def summarize(
    queries: Sequence[str], searched: Mapping[str, Sequence[str]], rules: Rules, previous: str
) -> tuple[str, list[str]]:
    """(the new `searches` cell, warnings); blank for a site without title searches."""
    if not searched:
        return "", []
    before = _usual(previous)
    parts, warnings = [], []
    for query in dict.fromkeys(queries):
        usual = before.get(query)
        titles = searched.get(query)
        if titles is None:
            parts.append(f"{query}: not finished" + (f", usual {usual:.1f}" if usual else ""))
            continue
        fit = sum(rules.title_ok(t) for t in titles)
        if not fit and usual is not None and usual >= WARN_FROM:
            warnings.append(f"CHECK SEARCH {query!r}: usually {usual:.0f} fitting jobs, now none")
        usual = fit if usual is None else usual + WEIGHT * (fit - usual)
        parts.append(f"{query}: {len(titles)} found, {fit} fit, usual {usual:.1f}")
    return SEPARATOR.join(parts), warnings
