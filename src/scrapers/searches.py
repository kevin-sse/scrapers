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
NOT_REACHED = "not reached"  # rate limited before this title's turn
PARTLY = "partly read"
_USUAL = re.compile(r"^(.*): .*\busual (\d+(?:\.\d+)?)$")


def _usual(cell: str) -> dict[str, float]:
    found = (_USUAL.match(part) for part in cell.split(SEPARATOR))
    return {m[1]: float(m[2]) for m in found if m}


def resume(queries: Sequence[str], previous: str) -> list[str]:
    """The titles in turn, starting where a rate limit stopped the last run."""
    state = dict(part.split(": ", 1) for part in previous.split(SEPARATOR) if ": " in part)
    skipped = [state.get(q, "").startswith(NOT_REACHED) for q in queries]
    for i, query in enumerate(queries):
        if state.get(query, "").startswith(PARTLY):
            # A title too long for a whole run must not hold up the others.
            start = i + 1 if skipped[i - 1] else i
        elif skipped[i] and not skipped[i - 1]:
            start = i
        else:
            continue
        start %= len(queries)
        return [*queries[start:], *queries[:start]]
    return list(queries)


def summarize(
    queries: Sequence[str],
    searched: Mapping[str, Sequence[str]],
    rules: Rules,
    previous: str,
    cut_off: str = "",
) -> tuple[str, list[str]]:
    """(the new `searches` cell, warnings); blank for a site without title searches."""
    if not searched and not cut_off:
        return "", []
    before = _usual(previous)
    parts, warnings = [], []
    for query in dict.fromkeys(queries):
        usual = before.get(query)
        titles = searched.get(query)
        if titles is None:
            parts.append(
                f"{query}: {PARTLY if query == cut_off else NOT_REACHED}"
                + (f", usual {usual:.1f}" if usual else "")
            )
            continue
        fit = sum(rules.title_ok(t) for t in titles)
        if not fit and usual is not None and usual >= WARN_FROM:
            warnings.append(f"CHECK SEARCH {query!r}: usually {usual:.0f} fitting jobs, now none")
        usual = fit if usual is None else usual + WEIGHT * (fit - usual)
        parts.append(f"{query}: {len(titles)} found, {fit} fit, usual {usual:.1f}")
    return SEPARATOR.join(parts), warnings
