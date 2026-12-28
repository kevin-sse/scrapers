"""Getro job boards, read from a saved page."""

from __future__ import annotations

import json

import pytest
from helpers import StubHttp, fixture_text

from scrapers.run import SOURCES
from scrapers.sources.base import field_changes
from scrapers.sources.getro import BOARDS, Getro

PAGE = fixture_text("getro.html")
START = PAGE.index('"found":') + len('"found":')
_, END = json.JSONDecoder().raw_decode(PAGE, START)
EMPTY = PAGE[:START] + "[]" + PAGE[END:]
KHOSLA = BOARDS[2]


def test_reads_both_searches_and_keeps_a_job_once() -> None:
    http = StubHttp([PAGE, PAGE])
    result = KHOSLA.fetch(http, {})
    assert field_changes(KHOSLA, result) == ([], [])
    assert [r[1]["searchable_locations"] for r in http.requests if r[1]] == [
        "United States",
        "Remote",
    ]
    assert len(result.jobs) == 5
    job = result.jobs[0]
    assert (job.site, job.job_id, job.work_mode) == ("khosla", "getro-102529430", "remote")
    assert job.places[0].countries == {"US"}
    assert job.salary.startswith("200,000") and job.salary.endswith("USD per year")
    assert "getro.com" not in job.job_url and "khoslaventures" not in job.job_url


def test_a_page_without_its_jobs_is_asked_again_a_minute_later() -> None:
    waits: list[float] = []
    http = StubHttp([PAGE, EMPTY, PAGE])
    http.pause = waits.append  # type: ignore[method-assign]
    result = KHOSLA.fetch(http, {})
    asked = [r[1]["searchable_locations"] for r in http.requests if r[1]]
    assert asked == ["United States", "Remote", "Remote"]  # only the empty one again
    assert max(waits) > 60  # the site caches an answer for that long
    assert result.jobs and not result.notes


def test_a_board_that_never_shows_jobs_is_an_error_not_an_empty_board() -> None:
    with pytest.raises(ValueError, match="without its jobs"):
        KHOSLA.fetch(StubHttp([EMPTY] * 6), {})


def test_an_address_copied_from_the_board_replaces_the_searches() -> None:
    http = StubHttp([PAGE])
    KHOSLA.fetch(http, {"url": "https://jobs.khoslaventures.com/jobs?filter=eyJhIjoxfQ%3D%3D"})
    assert http.requests == [(KHOSLA.url, {"filter": "eyJhIjoxfQ=="})]
    with pytest.raises(ValueError, match="must be a search on"):
        KHOSLA.fetch(StubHttp([]), {"url": "https://jobs.accel.com/jobs?q=x"})


def test_every_board_is_a_site() -> None:
    assert all(isinstance(SOURCES[b.name], Getro) for b in BOARDS)


def test_two_recorded_searches_are_both_read() -> None:
    http = StubHttp([PAGE, PAGE])
    KHOSLA.fetch(http, {"url": [f"{KHOSLA.url}?q=full", f"{KHOSLA.url}?q=back"]})
    assert [r[1] for r in http.requests] == [{"q": "full"}, {"q": "back"}]
