"""Per-site pacing: rate, feed window and suggested check interval."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from scrapers.pacing import cells, measure

NOW = datetime(2026, 12, 4, 12, 0, tzinfo=UTC)
H = timedelta(hours=1)


def test_first_fetch_gives_no_rate_or_suggestion() -> None:
    pace = measure(40, NOW, None, "", "", NOW - 100 * H, False)
    assert pace.new_per_day is None
    assert cells(pace) == {
        "new_per_day": "",
        "measured_h": "",
        "window_h": "100",
        "suggested_interval_h": "",
    }


def test_no_suggestion_before_a_day_of_data() -> None:
    # One quiet 4-hour stretch must not push a site to weekly checks.
    pace = measure(0, NOW, NOW - 4 * H, "", "", None, True)
    assert pace.new_per_day == 0
    assert pace.measured_h == 4
    assert pace.suggested_h is None


def test_busy_site_is_checked_hourly() -> None:
    # 48 new matching jobs a day = one every 30 min → floor of 1 h.
    pace = measure(12, NOW, NOW - 6 * H, "48", "24", NOW - 200 * H, False)
    assert pace.new_per_day == pytest.approx(48)
    assert pace.measured_h == 30
    assert pace.suggested_h == 1


def test_quiet_site_is_checked_weekly() -> None:
    pace = measure(0, NOW, NOW - 6 * H, "0.0", "120", None, True)
    assert pace.new_per_day == 0
    assert pace.suggested_h == 168


def test_short_feed_window_caps_the_interval() -> None:
    # Rate alone would allow 48 h, but the feed only reaches back 20 h.
    pace = measure(1, NOW, NOW - 48 * H, "", "", NOW - 20 * H, False)
    assert pace.window_h == 20
    assert pace.suggested_h == 6  # half the window (10 h), stepped down
    assert pace.gap  # the oldest job is newer than the last fetch


def test_early_average_weights_runs_by_their_hours() -> None:
    # 18 h at 10/day, then 6 h with nothing: (18 x 10 + 6 x 0) / 24 = 7.5.
    pace = measure(0, NOW, NOW - 6 * H, "10", "18", None, True)
    assert pace.new_per_day == pytest.approx(7.5)
    assert pace.suggested_h == 3  # 24 / 7.5 = 3.2 h, stepped down


def test_later_average_forgets_slowly() -> None:
    pace = measure(0, NOW, NOW - 6 * H, "10", "500", None, True)
    assert pace.new_per_day is not None
    assert 9.1 < pace.new_per_day < 9.3  # 6 h moves a 3-day memory about 8 %


def test_complete_fetch_has_no_window_and_no_gap() -> None:
    pace = measure(2, NOW, NOW - H, "", "", NOW - timedelta(minutes=10), True)
    assert pace.window_h is None
    assert not pace.gap


def test_unreadable_previous_rate_starts_over() -> None:
    pace = measure(6, NOW, NOW - 24 * H, "n/a", "300", None, True)
    assert (pace.new_per_day, pace.measured_h) == (6, 24)
    assert pace.suggested_h == 3  # 24 / 6 = 4 h, stepped down
