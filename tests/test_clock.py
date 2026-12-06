from datetime import UTC, datetime

from scrapers.core.clock import parse_stamp, sheet_date, stamp


def test_stamps_are_us_central_with_daylight_saving() -> None:
    assert stamp(datetime(2026, 12, 6, 2, 22, 59, tzinfo=UTC)) == "2026-12-05T20:22:59-06:00"
    assert stamp(datetime(2026, 7, 1, 12, 0, tzinfo=UTC)) == "2026-07-01T07:00:00-05:00"


def test_old_utc_stamps_still_parse() -> None:
    old, new = parse_stamp("2026-12-06T02:22:59Z"), parse_stamp("2026-12-05T20:22:59-06:00")
    assert old is not None and old == new


def test_sheet_date_is_the_central_date() -> None:
    assert sheet_date(datetime(2026, 12, 6, 3, 0, tzinfo=UTC)).isoformat() == "2026-12-05"
