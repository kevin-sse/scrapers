"""Run loop against an in-memory sheet."""

from __future__ import annotations

import json
from collections.abc import Sequence
from datetime import UTC, date, datetime, timedelta
from typing import Any, ClassVar
from zoneinfo import ZoneInfo

from helpers import StubHttp

from scrapers.core.fake_sheets import FakeSheets
from scrapers.core.job import CONTRACT_HEADER, Job
from scrapers.core.location import classify
from scrapers.core.sheets import InputOption, SheetsError
from scrapers.http import Http
from scrapers.run import run
from scrapers.sources.base import FetchResult, Source

JOBS = "jobs-sheet"
OWN = "own-sheet"
TZ = ZoneInfo("America/New_York")
NOW = datetime(2026, 12, 4, 15, 0, tzinfo=UTC)
DEFAULT = json.dumps({"title_include": ["software engineer"], "title_exclude": ["staff"]})
SCRAPERS_HEADER = ["site", "scraper", "enabled", "interval_hours", "sheet", "criteria", "status"]


def job(site: str, n: int, title: str = "Software Engineer", **kw: Any) -> Job:
    base: dict[str, Any] = dict(
        site=site,
        job_id=f"{site}-{n}",
        title=title,
        job_url=f"https://{site}.example/jobs/{n}",
        company=f"Co {n}",
        apply_links=[f"https://{site}.example/jobs/{n}"],
        location="Remote, US",
        places=[classify("Remote, US")],
        work_mode="remote",
        posted_at=date(2026, 12, 3),
        description_html="<p>Python and React</p>",
    )
    base.update(kw)
    return Job(**base)


class FakeSource:
    def __init__(
        self, name: str, jobs: list[Job] | Exception, option_keys: frozenset[str] = frozenset()
    ) -> None:
        self.name = name
        self.option_keys = option_keys
        self._jobs = jobs
        self.calls = 0
        self.oldest: datetime | None = None
        self.options: dict[str, Any] = {}
        self.used_fields: frozenset[str] = frozenset()
        self.known_fields: frozenset[str] = frozenset()
        self.fields: set[str] = set()
        self.searched: dict[str, list[str]] = {}

    def fetch(self, http: Http, options: dict[str, Any]) -> FetchResult:
        self.calls += 1
        self.options = dict(options)
        if isinstance(self._jobs, Exception):
            raise self._jobs
        return FetchResult(
            list(self._jobs),
            oldest_posted=self.oldest,
            fields_seen=set(self.fields),
            searched=dict(self.searched),
        )


def sheets(rows: list[list[str]], default: str = DEFAULT) -> FakeSheets:
    fake = FakeSheets()
    fake.put_tab(
        JOBS, "Scrapers", [SCRAPERS_HEADER, ["_default", "", "", "", "", default, ""], *rows]
    )
    fake.book(OWN)
    return fake


def row(site: str, enabled: str = "TRUE", criteria: str = "", every: str = "") -> list[str]:
    return [
        site,
        "scrapers",
        enabled,
        every,
        "https://docs.google.com/spreadsheets/d/own/edit",
        criteria,
        "",
    ]


def go(fake: FakeSheets, sources: dict[str, Source], now: datetime = NOW, **kw: Any) -> int:
    return run(fake, JOBS, OWN, StubHttp([]), TZ, now=now, sources=sources, **kw)


def status(fake: FakeSheets) -> dict[str, dict[str, str]]:
    grid = fake.grid(JOBS, "Scrapers")
    header = grid[0]
    return {
        r[0]: dict(zip(header, r + [""] * (len(header) - len(r)), strict=True)) for r in grid[1:]
    }


def test_first_run_writes_rows_then_second_run_adds_nothing() -> None:
    fake = sheets([row("a")])
    src = FakeSource("a", [job("a", 1), job("a", 2), job("a", 3, title="Staff Software Engineer")])
    assert go(fake, {"a": src}) == 0

    grid = fake.grid(OWN, "2026-12-04")  # tab named by New York date
    assert grid[0] == CONTRACT_HEADER
    assert [r[0] for r in grid[1:]] == ["a-1", "a-2"]  # staff title filtered out
    first = dict(zip(CONTRACT_HEADER, grid[1], strict=False))
    assert first["title"].startswith('=HYPERLINK("https://a.example/jobs/1"')
    assert first["posted_at"] == "2026-12-03"  # stored as text, the "'" consumed
    assert "stack" not in CONTRACT_HEADER
    assert len(first["desc_sig"]) == 16
    assert status(fake)["a"]["status"] == "ok"
    assert status(fake)["a"]["last_counts"] == "fetched 3 · matched 2 · new 2"

    assert go(fake, {"a": src}, now=NOW + timedelta(hours=6)) == 0
    assert len(fake.grid(OWN, "2026-12-04")) == 3
    assert status(fake)["a"]["last_counts"] == "fetched 3 · matched 2 · new 0"
    assert "_status" not in fake.book(OWN)  # status lives only in the Jobs sheet
    assert len(fake.grid(JOBS, "Scrapers")) == 3  # header, _default, a: no rows added


def test_tab_date_uses_new_york_time() -> None:
    fake = sheets([row("a")])
    late = datetime(2026, 12, 5, 2, 0, tzinfo=UTC)  # still Dec 4 in New York
    go(fake, {"a": FakeSource("a", [job("a", 1, posted_at=date(2026, 12, 4))])}, now=late)
    assert "2026-12-04" in fake.book(OWN)


def test_repeat_across_days_is_skipped() -> None:
    fake = sheets([row("a")])
    src = FakeSource("a", [job("a", 1)])
    go(fake, {"a": src})
    go(fake, {"a": src}, now=NOW + timedelta(days=1))
    assert "2026-12-05" not in fake.book(OWN)  # nothing new → no new tab


class TimeoutAfterWrite(FakeSheets):
    """The first append writes, then reports a failure (like a timeout)."""

    failed = False

    def append(
        self, spreadsheet_id: str, tab: str, rows: Sequence[Sequence[str]], option: InputOption
    ) -> None:
        super().append(spreadsheet_id, tab, rows, option)
        if not self.failed:
            self.failed = True
            raise SheetsError(503, "deadline exceeded")


def test_append_timeout_after_write_is_not_duplicated() -> None:
    fake = TimeoutAfterWrite()
    fake.put_tab(
        JOBS, "Scrapers", [SCRAPERS_HEADER, ["_default", "", "", "", "", DEFAULT, ""], row("a")]
    )
    fake.book(OWN)
    assert go(fake, {"a": FakeSource("a", [job("a", 1), job("a", 2)])}) == 0
    ids = [r[0] for r in fake.grid(OWN, "2026-12-04")[1:]]
    assert ids == ["a-1", "a-2"]


def test_failing_site_does_not_stop_the_next() -> None:
    fake = sheets([row("bad"), row("good")])
    code = go(
        fake,
        {
            "bad": FakeSource("bad", RuntimeError("boom")),
            "good": FakeSource("good", [job("good", 1)]),
        },
    )
    assert code == 1
    s = status(fake)
    assert s["bad"]["status"] == "error"
    assert "boom" in s["bad"]["last_error"]
    assert s["good"]["status"] == "ok"
    assert [r[0] for r in fake.grid(OWN, "2026-12-04")[1:]] == ["good-1"]


def test_bad_criteria_and_disabled() -> None:
    fake = sheets([row("a", criteria='{"contries": ["US"]}'), row("b", enabled="FALSE")])
    a, b = FakeSource("a", [job("a", 1)]), FakeSource("b", [job("b", 1)])
    assert go(fake, {"a": a, "b": b}) == 1
    s = status(fake)
    assert s["a"]["status"] == "bad_criteria"
    assert s["a"]["last_error"] == 'criteria: unknown key "contries"'
    assert s["b"]["status"] == "disabled"
    assert a.calls == 0 and b.calls == 0


def test_interval_skips_until_due_and_keeps_last_run_at() -> None:
    fake = sheets([row("a", every="5")])
    src = FakeSource("a", [job("a", 1)])
    go(fake, {"a": src})
    first_run = status(fake)["a"]["last_run_at"]
    assert first_run == "2026-12-04T09:00:00-06:00"  # US Central
    assert status(fake)["a"]["next_run_at"] == "2026-12-04T14:00:00-06:00"  # + 5 h

    go(fake, {"a": src}, now=NOW + timedelta(hours=3))
    s = status(fake)["a"]
    assert s["status"] == "ok"  # a skip keeps the last real status
    assert s["last_run_at"] == first_run  # and never moves last_run_at
    assert s["next_run_at"] == "2026-12-04T14:00:00-06:00"  # last run + interval
    assert s["last_counts"] == "fetched 1 · matched 1 · new 1"
    assert src.calls == 1

    # Up to 30 min early counts as due, so sites due close together share one run.
    go(fake, {"a": src}, now=NOW + timedelta(hours=4, minutes=31))
    assert status(fake)["a"]["status"] == "ok"
    assert src.calls == 2


def test_force_runs_sites_that_are_not_due() -> None:
    fake = sheets([row("a", every="168")])
    src = FakeSource("a", [job("a", 1)])
    go(fake, {"a": src})
    go(fake, {"a": src}, now=NOW + timedelta(hours=1))
    assert src.calls == 1
    go(fake, {"a": src}, now=NOW + timedelta(hours=1), force=True)
    assert src.calls == 2


def test_blank_or_bad_interval_means_every_6_hours() -> None:
    fake = sheets([row("a"), row("b", every="soon")])
    a, b = FakeSource("a", [job("a", 1)]), FakeSource("b", [job("b", 1)])
    go(fake, {"a": a, "b": b})
    go(fake, {"a": a, "b": b}, now=NOW + timedelta(hours=5))
    assert (a.calls, b.calls) == (1, 1)
    go(fake, {"a": a, "b": b}, now=NOW + timedelta(hours=5, minutes=31))
    assert (a.calls, b.calls) == (2, 2)


def test_queries_default_to_title_include() -> None:
    fake = sheets([row("a")], default=json.dumps({"title_include": ["data engineer", "re:x"]}))
    src = FakeSource("a", [], option_keys=frozenset({"queries"}))
    go(fake, {"a": src})
    assert src.options == {"queries": ["data engineer"]}
    fake = sheets([row("a", criteria='{"source": {"queries": ["etl"]}}')])
    go(fake, {"a": src})
    assert src.options == {"queries": ["etl"]}


def test_site_flags_join_text_flags_and_can_drop() -> None:
    default = json.dumps(
        {
            "title_include": ["software engineer"],
            "flags": {"clearance": ["security clearance"], "visa": ["visa sponsorship"]},
            "drop_flags": ["clearance"],
        }
    )
    fake = sheets([row("a")], default=default)
    jobs = [
        job("a", 1, flags=["clearance"]),  # the site's own field says so
        job("a", 2, description_html="<p>Visa sponsorship offered</p>"),
    ]
    go(fake, {"a": FakeSource("a", jobs)})
    grid = fake.grid(OWN, "2026-12-04")
    assert [r[0] for r in grid[1:]] == ["a-2"]
    assert (
        dict(zip(CONTRACT_HEADER, grid[1], strict=False))["flags"] == "visa"
    )  # fake sheet consumes the text marker


def test_missing_site_fields_mark_the_site_changed() -> None:
    fake = sheets([row("a")])
    src = FakeSource("a", [job("a", 1)])
    src.used_fields = frozenset({"id", "title"})
    src.known_fields = frozenset({"logo"})
    src.fields = {"id", "logo", "salary_band"}
    assert go(fake, {"a": src}) == 1  # fails the workflow, so GitHub emails the owner
    s = status(fake)["a"]
    assert s["status"] == "changed"
    assert s["last_error"].startswith("site changed: fields missing title")
    assert "new site fields: salary_band" in s["last_counts"]
    assert len(fake.grid(OWN, "2026-12-04")) == 2  # rows still written


def test_dry_run_writes_nothing(capsys: Any) -> None:
    fake = sheets([row("a")])
    assert go(fake, {"a": FakeSource("a", [job("a", 1)])}, dry_run=True) == 0
    assert fake.book(OWN) == {}
    assert "a-1 | Software Engineer | Co 1" in capsys.readouterr().out


def test_unknown_site_is_an_error() -> None:
    fake = sheets([row("mystery")])
    assert go(fake, {}) == 1
    assert status(fake)["mystery"]["last_error"] == "no adapter for site 'mystery'"


def test_old_and_wrong_location_jobs_dropped() -> None:
    fake = sheets([row("a")])
    jobs = [
        job("a", 1, posted_at=date(2026, 11, 1)),
        job("a", 2, location="UK Only", places=[classify("UK Only")]),
        job("a", 3, work_mode="onsite"),
        job("a", 4),
    ]
    go(fake, {"a": FakeSource("a", jobs)})
    assert [r[0] for r in fake.grid(OWN, "2026-12-04")[1:]] == ["a-4"]


def test_existing_tab_missing_columns_get_added() -> None:
    fake = sheets([row("a")])
    fake.put_tab(OWN, "2026-12-04", [["job_id", "title"], ["old-1", "Old"]])
    go(fake, {"a": FakeSource("a", [job("a", 1)])})
    grid = fake.grid(OWN, "2026-12-04")
    assert grid[0][:2] == ["job_id", "title"]
    assert set(CONTRACT_HEADER) <= set(grid[0])
    new = dict(zip(grid[0], grid[2], strict=False))
    assert new["job_id"] == "a-1" and new["job_site"] == "a"


def test_status_records_pace_and_skips_keep_it() -> None:
    fake = sheets([row("a", every="5")])
    go(fake, {"a": FakeSource("a", [job("a", 1)])})
    first = status(fake)["a"]
    assert first["new_per_day"] == "" and first["suggested_interval_h"] == ""

    three = FakeSource("a", [job("a", n) for n in range(1, 4)])
    go(fake, {"a": three}, now=NOW + timedelta(hours=24))
    s = status(fake)["a"]
    assert (s["new_per_day"], s["measured_h"]) == ("2.0", "24")  # 2 new in 24 h
    assert s["suggested_interval_h"] == "12"

    go(fake, {"a": FakeSource("a", [])}, now=NOW + timedelta(hours=25))
    s = status(fake)["a"]
    assert s["status"] == "ok"
    assert (s["new_per_day"], s["suggested_interval_h"]) == ("2.0", "12")


def test_status_columns_added_to_scrapers_tab_and_rows_found_by_site() -> None:
    fake = sheets([row("a"), row("b")])
    go(fake, {"a": FakeSource("a", [job("a", 1)]), "b": FakeSource("b", [job("b", 1)])})
    header = fake.grid(JOBS, "Scrapers")[0]
    assert header[:7] == SCRAPERS_HEADER  # your columns stay where they are
    assert {"new_per_day", "suggested_interval_h", "next_run_at"} <= set(header[7:])

    grid = fake.grid(JOBS, "Scrapers")
    grid[2], grid[3] = grid[3], grid[2]  # you sort the tab between runs
    go(
        fake,
        {"a": FakeSource("a", [job("a", 1)]), "b": FakeSource("b", [])},
        now=NOW + timedelta(hours=6),
    )
    s = status(fake)
    assert s["a"]["last_counts"] == "fetched 1 · matched 1 · new 0"
    assert s["b"]["last_counts"] == "fetched 0 · matched 0 · new 0"
    assert s["a"]["criteria"] == "" and s["b"]["scraper"] == "scrapers"  # settings untouched


def test_short_feed_window_is_reported() -> None:
    fake = sheets([row("a")])
    go(fake, {"a": FakeSource("a", [job("a", 1)])})
    src = FakeSource("a", [job("a", 2)])
    src.oldest = NOW + timedelta(hours=10)  # feed starts after the last fetch
    go(fake, {"a": src}, now=NOW + timedelta(hours=12))
    s = status(fake)["a"]
    assert "jobs may be missed" in s["last_counts"]
    assert s["window_h"] == "2"
    assert s["suggested_interval_h"] == ""  # only 12 h measured so far


def test_old_rows_of_a_limited_site_are_emptied_even_when_it_is_off() -> None:
    fake = sheets([row("startupjobs", enabled="FALSE")])
    cells = {"job_id": "suj-1", "job_site": "startupjobs", "title": "Engineer"}
    old = [cells.get(h, "") for h in CONTRACT_HEADER]
    fake.put_tab(OWN, "2026-11-28", [CONTRACT_HEADER, old])
    fake.put_tab(OWN, "2026-11-29", [CONTRACT_HEADER, old])
    source = FakeSource("startupjobs", [])
    run(fake, JOBS, OWN, StubHttp([]), TZ, now=NOW, sources={"startupjobs": source})
    title = CONTRACT_HEADER.index("title")
    assert fake.grid(OWN, "2026-11-28")[1][title] == ""
    assert fake.grid(OWN, "2026-11-29")[1][title] == "Engineer"


def test_title_search_counts_are_kept_and_a_dead_search_is_reported() -> None:
    fake = sheets([row("a")])
    src = FakeSource("a", [], frozenset({"queries"}))
    src.searched = {"software engineer": ["Software Engineer"] * 8}
    assert go(fake, {"a": src}) == 0
    assert status(fake)["a"]["searches"] == "software engineer: 8 found, 8 fit, usual 8.0"
    assert "CHECK SEARCH" not in status(fake)["a"]["last_counts"]

    src.searched = {"software engineer": []}
    assert go(fake, {"a": src}, now=NOW + timedelta(hours=6)) == 0  # a warning, not a failure
    s = status(fake)["a"]
    assert (s["status"], s["searches"]) == ("ok", "software engineer: 0 found, 0 fit, usual 6.4")
    assert "CHECK SEARCH 'software engineer': usually 8 fitting jobs, now none" in s["last_counts"]


def test_each_recorded_search_is_read_and_a_job_in_both_is_saved_once() -> None:
    class Site(FakeSource):
        urls: ClassVar[list[str]] = []

        def fetch(self, http: Http, options: dict[str, Any]) -> FetchResult:
            self.urls.append(options["url"])
            n = len(self.urls)
            oldest = NOW - timedelta(hours=10 * n)
            return FetchResult([job("a", 1), job("a", n + 1)], oldest_posted=oldest)

    site = Site("a", [], frozenset({"url"}))
    fake = sheets([row("a", criteria='{"source": {"url": ["https://a/1", "https://a/2"]}}')])
    assert go(fake, {"a": site}) == 0
    assert site.urls == ["https://a/1", "https://a/2"]
    found = status(fake)["a"]
    assert "fetched 3 · matched 3 · new 3" in found["last_counts"]
    assert float(found["window_h"]) == 10  # the search that reaches back least
