"""The TheirStack fetcher is started when due, and its output stays out of the public log."""

from __future__ import annotations

import logging
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest
from helpers import StubHttp

from scrapers import theirstack
from scrapers.core.fake_sheets import FakeSheets
from scrapers.core.table import Header
from scrapers.run import run

NOW = datetime(2026, 12, 4, 15, 0, tzinfo=UTC)
HEADER = ["site", "scraper", "enabled", "interval_hours", "sheet", "criteria", "last_run_at"]
OK = """
import os
open("ran", "a").write(os.environ["GOOGLE_SPREADSHEET_ID"] + str("SHEET_ID" in os.environ))
print("INFO trying account 7 private@example.com")
print("INFO run: added 12 jobs (run budget 20 of 90 today; #7 out of credits)")
"""


def fetcher(folder: Path, code: str) -> Path:
    (folder / "src").mkdir()
    (folder / "src" / "main.py").write_text(code)
    (folder / ".venv" / "bin").mkdir(parents=True)
    (folder / ".venv" / "bin" / "python").symlink_to(sys.executable)
    return folder


def go(fake: FakeSheets, now: datetime = NOW, dry_run: bool = False) -> tuple[int, dict[str, str]]:
    http = StubHttp([])
    code = run(fake, "jobs", "own", http, ZoneInfo("UTC"), now=now, sources={}, dry_run=dry_run)
    grid = fake.grid("jobs", "Scrapers")
    return code, Header(grid[0]).as_dict(grid[2])


@pytest.fixture
def fake() -> FakeSheets:
    out = FakeSheets()
    link = "https://docs.google.com/spreadsheets/d/TS-SHEET/edit"
    default = ["_default", "", "", "", "", '{"title_include": ["engineer"]}', ""]
    row = ["theirstack", "scrapers", "TRUE", "4", link, "", ""]
    out.put_tab("jobs", "Scrapers", [HEADER, default, row])
    out.book("own")
    return out


def test_it_runs_when_due_and_its_output_is_not_logged(
    fake: FakeSheets,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.INFO)
    monkeypatch.setenv(theirstack.DIR_VARIABLE, str(fetcher(tmp_path, OK)))
    monkeypatch.setenv("SHEET_ID", "not for the fetcher")
    code, row = go(fake)
    assert (code, row["status"], row["last_counts"]) == (0, "ok", "added 12 jobs")
    assert "account" not in caplog.text and "credits" not in caplog.text

    go(fake, NOW + timedelta(hours=1))
    go(fake, NOW + timedelta(hours=5), dry_run=True)
    assert (tmp_path / "ran").read_text() == "TS-SHEETFalse", "neither early nor in a dry run"
    go(fake, NOW + timedelta(hours=4))
    assert (tmp_path / "ran").read_text() == "TS-SHEETFalse" * 2


def test_a_failure_shows_in_the_row_without_details(
    fake: FakeSheets, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    code = "raise SystemExit('proxy user:pw is dead')"
    monkeypatch.setenv(theirstack.DIR_VARIABLE, str(fetcher(tmp_path, code)))
    result, row = go(fake)
    assert (result, row["status"]) == (1, "error")
    assert "exit code 1" in row["last_error"] and "pw" not in row["last_error"]


def test_a_missing_checkout_is_an_error_but_no_folder_is_a_local_run(
    fake: FakeSheets, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv(theirstack.DIR_VARIABLE, raising=False)
    assert go(fake)[0] == 0
    monkeypatch.setenv(theirstack.DIR_VARIABLE, str(tmp_path))
    code, row = go(fake)
    assert code == 1 and "not checked out" in row["last_error"]


def test_a_run_that_hangs_is_interrupted_so_it_can_record_its_credits(tmp_path: Path) -> None:
    code = """
import time
try:
    open("started", "w").close()
    time.sleep(60)
finally:
    open("recorded", "w").close()
"""
    folder = fetcher(tmp_path, code)
    with pytest.raises(RuntimeError, match="stopped after"):
        theirstack.fetch(folder, "TS-SHEET", time_limit_s=2)
    assert (folder / "recorded").exists()
