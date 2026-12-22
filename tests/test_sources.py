"""Source adapters against saved responses."""

from __future__ import annotations

from datetime import UTC, date, datetime

import pytest
from helpers import StubHttp, fixture

from scrapers.http import HttpError
from scrapers.sources.remoteok import RemoteOK
from scrapers.sources.remotive import Remotive
from scrapers.sources.workable import Workable, rotate


def test_workable_fields_and_paging() -> None:
    page1, page2 = fixture("workable_page1.json"), fixture("workable_page2.json")
    http = StubHttp([page1, page2])
    result = Workable().fetch(http, {"queries": ["software engineer"]})

    assert len(http.requests) == 2
    assert "pageToken" not in (http.requests[0][1] or {})
    assert (http.requests[1][1] or {})["pageToken"] == page1["nextPageToken"]
    assert (http.requests[0][1] or {})["workplace"] == "remote"
    assert result.notes[0] == "pages 2"

    first = page1["jobs"][0]
    job = result.jobs[0]
    assert job.job_id == f"wk-{first['id']}"
    assert job.site == "workable"
    assert job.title == first["title"]
    assert job.job_url == first["url"]
    assert job.apply_links == [first["url"]]
    assert job.company == first["company"]["title"]
    assert job.company_url == first["company"]["website"]
    assert job.work_mode == "remote"
    assert job.posted_at == date.fromisoformat(first["created"][:10])
    assert any("US" in p.countries for p in job.places)
    assert job.description_html


def test_workable_dedups_across_queries() -> None:
    page = fixture("workable_page2.json")
    one = Workable().fetch(StubHttp([page]), {"queries": ["a"]})
    two = Workable().fetch(StubHttp([page, page]), {"queries": ["a", "b"]})
    assert [j.job_id for j in two.jobs] == [j.job_id for j in one.jobs]


def test_workable_merges_city_copies() -> None:
    page = fixture("workable_page2.json")
    titles = [(j["company"]["title"], j["title"]) for j in page["jobs"]]
    copies = titles.count(("Terabase Energy", "Software Engineering Manager"))
    assert copies == 4  # the fixture lists one role in four cities
    result = Workable().fetch(StubHttp([page]), {"queries": ["a"]})
    terabase = [j for j in result.jobs if j.company == "Terabase Energy"]
    assert len(terabase) == 1
    ids = sorted(
        f"wk-{j['id']}" for j in page["jobs"] if j["company"]["title"] == "Terabase Energy"
    )
    assert terabase[0].job_id == ids[0]  # smallest id kept, stable across runs
    assert terabase[0].location.count(" / ") == 3
    assert "city copies merged 3" in result.notes


def test_workable_reports_cap_hit() -> None:
    page1 = fixture("workable_page1.json")
    http = StubHttp([page1])
    result = Workable().fetch(http, {"queries": ["software engineer"], "max_pages": 1})
    assert result.notes[0] == "pages 1"
    assert result.notes[-1] == "cap hit: 'software engineer'"


def test_remoteok_skips_legal_notice_and_maps_fields() -> None:
    data = fixture("remoteok.json")
    result = RemoteOK().fetch(StubHttp([data]), {})
    assert len(result.jobs) == len(data) - 1  # element 0 is the legal notice
    item = data[1]
    job = result.jobs[0]
    assert job.job_id == f"rok-{item['id']}"
    assert job.title == item["position"]
    assert job.job_url == item["url"]
    assert job.work_mode == "remote"
    assert job.location == item["location"]
    salaried = [j for j in result.jobs if j.salary]
    assert salaried and salaried[0].salary.startswith("$")
    assert all(j.salary == "" for j in result.jobs[:2])  # 0/0 = no salary in the fixture


def test_remoteok_salary_forms() -> None:
    from scrapers.sources.remoteok import _salary

    assert _salary({"salary_min": "0", "salary_max": "0"}) == ""
    assert _salary({"salary_min": "100000", "salary_max": "140000"}) == "$100,000–$140,000"
    assert _salary({"salary_min": "0", "salary_max": "90000"}) == "$90,000"


def test_remotive_fields() -> None:
    data = fixture("remotive.json")
    result = Remotive().fetch(StubHttp([data]), {})
    assert len(result.jobs) == len(data["jobs"])
    item = data["jobs"][0]
    job = result.jobs[0]
    assert job.job_id == f"rmt-{item['id']}"
    assert job.company == item["company_name"].strip()
    assert job.posted_at == date.fromisoformat(item["publication_date"][:10])
    assert job.location == item["candidate_required_location"]


def test_remotive_bad_response_raises() -> None:
    import pytest

    with pytest.raises(ValueError, match="no jobs list"):
        Remotive().fetch(StubHttp([{"oops": 1}]), {})


def test_repair_text() -> None:
    from scrapers.sources.base import repair_text

    assert repair_text("Engineer \u00e2\u0080\u0093 Java") == "Engineer – Java"
    assert repair_text("Zürich") == "Zürich"
    assert repair_text("plain") == "plain"


def test_sources_report_how_far_back_the_feed_reaches() -> None:
    rok = RemoteOK().fetch(StubHttp([fixture("remoteok.json")]), {})
    assert rok.oldest_posted == datetime(2026, 12, 3, 10, 0, 6, tzinfo=UTC)
    assert not rok.complete
    rmt = Remotive().fetch(StubHttp([fixture("remotive.json")]), {})
    assert rmt.oldest_posted == datetime(2026, 11, 4, 13, 39, 6, tzinfo=UTC)  # no zone = UTC


def test_workable_complete_only_without_cap_hit() -> None:
    pages = [fixture("workable_page1.json"), fixture("workable_page2.json")]
    full = Workable().fetch(StubHttp(pages), {"queries": ["a"]})
    assert full.complete
    capped = Workable().fetch(StubHttp(pages[:1]), {"queries": ["a"], "max_pages": 1})
    assert not capped.complete


def test_workable_keeps_pages_read_before_a_rate_limit() -> None:
    page1 = fixture("workable_page1.json")
    limited = HttpError("https://jobs.workable.com/api/v1/jobs", 429)
    result = Workable().fetch(StubHttp([page1, limited]), {"queries": ["a", "b"]})
    assert result.jobs and not result.complete
    assert result.notes[-1].startswith("rate limited after 1 pages at ")


def test_workable_rotates_the_first_query() -> None:
    assert rotate(["a", "b", "c"], 4) == ["b", "c", "a"]
    assert rotate([], 4) == []


def test_workable_fails_when_the_first_page_is_refused() -> None:
    limited = HttpError("https://jobs.workable.com/api/v1/jobs", 429)
    with pytest.raises(HttpError):
        Workable().fetch(StubHttp([limited]), {"queries": ["a"]})


def test_saved_responses_match_each_sources_field_lists() -> None:
    from scrapers.sources.base import field_changes

    cases = [
        (Workable(), [fixture("workable_page1.json"), fixture("workable_page2.json")], {}),
        (RemoteOK(), [fixture("remoteok.json")], {}),
        (Remotive(), [fixture("remotive.json")], {}),
    ]
    for source, pages, options in cases:
        result = source.fetch(StubHttp(pages), {"queries": ["a"], **options})
        assert field_changes(source, result) == ([], []), source.name
