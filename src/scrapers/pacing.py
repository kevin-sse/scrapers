"""How often each site is worth checking, measured from its own runs.

See architecture/sources.md, "Check frequency".

Numbers per site, written to its Jobs `Scrapers` row after every fetch:
- `new_per_day`: new matching jobs per day, a running average weighted by time;
- `measured_h`: hours of runs behind that average (no suggestion before 24 h);
- `window_h`: how far back the site's feed reaches (blank when the fetch read everything);
- `suggested_interval_h`: about one check per new matching job, never slower than half
  the window (so nothing falls off the feed between checks), from 1 hour to 1 week.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import datetime

MIN_H = 1
MAX_H = 168
STEPS = (1, 2, 3, 6, 12, 24, 48, 72, 168)
MEMORY_H = 72.0  # the average mostly reflects the last ~3 days
MIN_MEASURED_H = 24.0  # a few quiet hours say little about a site


@dataclass(frozen=True)
class Pace:
    new_per_day: float | None
    measured_h: float
    window_h: float | None
    suggested_h: int | None
    gap: bool  # the feed no longer reached back to the previous fetch


def _num(text: str) -> float | None:
    try:
        return float(text)
    except (TypeError, ValueError):
        return None


def _step_down(hours: float) -> int:
    hours = max(MIN_H, min(MAX_H, hours))
    return max(s for s in STEPS if s <= hours)


def measure(
    new: int,
    now: datetime,
    last_fetch: datetime | None,
    prev_new_per_day: str,
    prev_measured_h: str,
    oldest_posted: datetime | None,
    complete: bool,
) -> Pace:
    window_h = None
    gap = False
    if not complete and oldest_posted is not None:
        window_h = max(0.0, (now - oldest_posted).total_seconds() / 3600)
        gap = last_fetch is not None and oldest_posted > last_fetch

    previous = _num(prev_new_per_day)
    measured = _num(prev_measured_h) or 0.0
    if previous is None:
        measured = 0.0
    rate = previous
    since_h = (now - last_fetch).total_seconds() / 3600 if last_fetch else 0
    # The first fetch picks up a backlog of older jobs, so it says nothing about the rate.
    if last_fetch is not None and since_h > 0:
        latest = new * 24 / since_h
        # Weight by time covered, so a short run moves the average only a little.
        weight = 1 - math.exp(-since_h / MEMORY_H)
        if previous is not None and measured > 0:
            weight = max(weight, since_h / (measured + since_h))
            rate = weight * latest + (1 - weight) * previous
        else:
            rate = latest
        measured += since_h

    if rate is None or measured < MIN_MEASURED_H:
        return Pace(rate, measured, window_h, None, gap)
    limits = [24 / rate if rate > 0 else float(MAX_H)]
    if window_h is not None:
        limits.append(window_h / 2)
    return Pace(rate, measured, window_h, _step_down(min(limits)), gap)


def cells(pace: Pace) -> dict[str, str]:
    return {
        "new_per_day": "" if pace.new_per_day is None else f"{pace.new_per_day:.1f}",
        "measured_h": f"{pace.measured_h:.0f}" if pace.measured_h else "",
        "window_h": "" if pace.window_h is None else f"{pace.window_h:.0f}",
        "suggested_interval_h": "" if pace.suggested_h is None else str(pace.suggested_h),
    }
