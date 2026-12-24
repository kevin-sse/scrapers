"""Sites found by `find-sites` in December 2026, each read from a saved live response."""

from __future__ import annotations

from datetime import date

import pytest
from helpers import StubHttp, fixture, fixture_text

from scrapers.http import HttpError
from scrapers.sources.base import field_changes
from scrapers.sources.freshremoteroles import URL, FreshRemoteRoles
from scrapers.sources.jazzhr import JazzHR
from scrapers.sources.paylocity import Paylocity, board_of
from scrapers.sources.remotely import Remotely
from scrapers.sources.startupjobs import StartupJobs
from scrapers.sources.whoshiringdevs import WhosHiringDevs, split_place


def test_freshremoteroles_reads_countries_worldwide_and_salary() -> None:
    source = FreshRemoteRoles()
    result = source.fetch(StubHttp([fixture("freshremoteroles.json")]), {})
    assert field_changes(source, result) == ([], [])
    assert result.complete and result.oldest_posted is not None
    us, worldwide, brazil = result.jobs
    assert us.job_id == "frr-1ae013a3de00b3015e54200dfe56a292"
    assert us.company == "Vultr" and us.salary == "$135,000 - $150,000 a year"
    assert us.job_url.startswith("https://freshremoteroles.com/jobs/")
    assert us.places[0].countries == {"US"} and not us.places[0].worldwide
    assert worldwide.places[0].worldwide and not worldwide.places[0].countries
    assert brazil.places[0].countries == {"BR"}


def test_freshremoteroles_follows_next_and_stops_at_the_cap() -> None:
    more = {**fixture("freshremoteroles.json"), "next": "/api/v1/jobs?page=2&snapshot=abc"}
    http = StubHttp([more, fixture("freshremoteroles.json")])
    assert FreshRemoteRoles().fetch(http, {}).complete
    assert [r[0] for r in http.requests] == [URL, f"{URL}?page=2&snapshot=abc"]

    http = StubHttp([more])
    result = FreshRemoteRoles().fetch(http, {"max_pages": 1})
    assert len(http.requests) == 1 and not result.complete and "cap hit" in result.notes


def test_remotely_reads_mode_place_and_salary() -> None:
    source = Remotely()
    result = source.fetch(StubHttp([fixture("remotely.json")]), {})
    assert field_changes(source, result) == ([], [])
    assert result.complete  # fewer than a full page: nothing older is left
    remote, onsite, worldwide = result.jobs
    assert remote.job_id.startswith("rly-") and remote.work_mode == "remote"
    assert remote.places[0].countries == {"US"} and remote.salary == "136,600–205,000 USD"
    assert remote.description_html and remote.posted_at is not None
    assert onsite.work_mode == "onsite" and onsite.salary == ""
    assert worldwide.places[0].worldwide


def test_remotely_pages_by_offset_and_drops_jobs_pushed_onto_the_next_page() -> None:
    data = fixture("remotely.json")
    full = {**data, "jobs": data["jobs"][:1] * 100}
    http = StubHttp([full, data])
    result = Remotely().fetch(http, {})
    assert [(r[1] or {})["offset"] for r in http.requests] == ["0", "100"]
    assert len(result.jobs) == 3


def test_whoshiringdevs_reads_mode_and_place_from_the_description() -> None:
    source = WhosHiringDevs()
    result = source.fetch(StubHttp([fixture_text("whoshiringdevs.xml")]), {})
    assert field_changes(source, result) == ([], [])
    jobs = {j.job_id: j for j in result.jobs}
    assert len(jobs) == 7
    us = jobs["whd-1177"]
    assert (us.title, us.company) == ("Senior Software Engineer", "Widewail")
    assert us.work_mode == "remote" and us.places[0].countries == {"US"}
    assert jobs["whd-1167"].places[0].countries == {"EU"}
    # A city without the site's "remote" mark is an office job, not an unknown one.
    assert jobs["whd-1174"].work_mode == "onsite"
    assert jobs["whd-1195"].work_mode == "hybrid"
    assert jobs["whd-1147"].work_mode is None and jobs["whd-1147"].places == []


@pytest.mark.parametrize(
    ("facts", "expected"),
    [
        (" – remote · us. Level: Senior.", ("remote", "us")),
        (" – remote. Stack: Go.", ("remote", "")),
        (
            " – on-site, St. Louis, United States. Full-time.",
            ("onsite", "St. Louis, United States"),
        ),
        (". Level: Senior.", (None, "")),
    ],
)
def test_whoshiringdevs_place_forms(facts: str, expected: tuple[str | None, str]) -> None:
    assert split_place("Engineer at Acme" + facts, "Engineer at Acme") == expected


def test_jazzhr_opens_only_jobs_whose_title_matches() -> None:
    source = JazzHR()
    http = StubHttp([fixture_text("jazzhr.html"), fixture_text("jazzhr_job.html")])
    result = source.fetch(http, {"boards": {"brightvision": ""}, "queries": ["back-end software"]})
    assert len(http.requests) == 1  # no title has the phrase
    assert [j.work_mode for j in result.jobs] == ["remote", "remote", "onsite"]

    http = StubHttp([fixture_text("jazzhr.html"), fixture_text("jazzhr_job.html")])
    result = source.fetch(http, {"boards": {"brightvision": ""}, "queries": ["software engineer"]})
    assert field_changes(source, result) == ([], [])
    job = result.jobs[0]
    assert job.job_id == "jz-37n5tqjllo" and job.company == "Bright Vision Technologies"
    assert job.posted_at == date(2026, 12, 4)
    assert job.places[0].countries == {"US"} and job.work_mode == "remote"
    assert job.salary == "115,000–175,000 USD year" and job.description_html


def test_jazzhr_never_passes_off_an_undated_job_as_new() -> None:
    options = {"boards": {"b": ""}, "queries": ["software engineer"]}
    http = StubHttp([fixture_text("jazzhr.html"), HttpError("https://x", 410)])
    result = JazzHR().fetch(http, options)
    assert all("Software" not in j.title for j in result.jobs)
    assert "job pages not read 1" in result.notes
    capped = JazzHR().fetch(StubHttp([fixture_text("jazzhr.html")]), {**options, "max_pages": 0})
    assert "job pages not read 1" in capped.notes


def test_jazzhr_unknown_and_odd_boards_do_not_stop_the_others() -> None:
    unknown = '<link rel="canonical" href="https://www.jazzhr.com/job-seekers"/>'
    http = StubHttp([unknown, "<html>custom site</html>", fixture_text("jazzhr.html")])
    result = JazzHR().fetch(http, {"boards": ["none", "odd", "ok"]})
    assert {b: p.status for b, p in result.boards.items()} == {
        "none": "gone",
        "odd": "error",
        "ok": "ok",
    }


def test_paylocity_reads_a_board_and_knows_an_unknown_one() -> None:
    source = Paylocity()
    http = StubHttp([fixture_text("paylocity.html"), "<h1>Job Not Found</h1>"])
    result = source.fetch(http, {"boards": ["76bcc424", "none"]})
    assert field_changes(source, result) == ([], [])
    assert result.boards["none"].status == "gone"
    jobs = {j.job_id: j for j in result.jobs}
    web = jobs["pcy-4725032"]
    assert web.work_mode == "remote" and web.location == "Remote (Aurora, CO)"
    assert web.places[0].countries == {"US"} and web.posted_at == date(2026, 12, 10)
    assert web.company == "Library Systems & Services LLC"
    assert jobs["pcy-4647956"].work_mode == "onsite"


def test_paylocity_board_comes_from_the_company_link_not_the_brand_link() -> None:
    brand, main = "22b675be-f765-4d77-82ee-f6d8bc74ecab", "76bcc424-026d-4675-ae29-6b7421f8fb19"
    links = f"/Recruiting/Jobs/All/{brand} /Recruiting/PrivacyPolicy/List?key={main}"
    assert board_of(links) == main
    assert board_of(f'<a href="/recruiting/jobs/All/{brand}/Acme">') == brand
    assert board_of("<h1>Job Not Found</h1>") is None


def startupjobs_page(**changes: object) -> dict[str, object]:
    reply = fixture("startupjobs.json")
    reply["result"]["structuredContent"].update({"next_cursor": None, **changes})
    return dict(reply)


def test_startupjobs_searches_each_title_once_and_drops_repeats() -> None:
    source = StartupJobs()
    http = StubHttp([startupjobs_page(), startupjobs_page()])
    result = source.fetch(http, {"queries": ["software engineer", "full stack"]})
    assert field_changes(source, result) == ([], [])
    sent = [b["params"]["arguments"] for b in http.bodies]
    assert [a["q"] for a in sent] == ["software engineer", "full stack"]
    assert sent[0]["country"] == "US" and sent[0]["workplace_type"] == "remote"
    assert len(result.jobs) == 4 and result.complete
    job, hybrid = result.jobs[:2]
    assert job.job_id == "suj-6654883" and job.company == "Solace"
    assert job.job_url.startswith("https://startup.jobs/senior-full-stack-engineer-solace")
    assert job.company_url == "https://www.solace.health/" and job.salary.startswith("$150,000")
    assert job.work_mode == "remote" and job.places[0].countries == {"US"}
    assert hybrid.work_mode == "hybrid" and hybrid.location == "Herndon, Virginia, U.S."


def test_startupjobs_follows_the_cursor_and_notes_the_cap() -> None:
    http = StubHttp([startupjobs_page(next_cursor="42"), startupjobs_page()])
    assert StartupJobs().fetch(http, {"queries": ["x"]}).complete
    assert http.bodies[1]["params"]["arguments"]["cursor"] == "42"

    http = StubHttp([startupjobs_page(next_cursor="42")])
    result = StartupJobs().fetch(http, {"queries": ["x"], "max_pages": 1})
    assert not result.complete and result.notes == ["cap hit: x"]


def test_startupjobs_reports_a_refused_search() -> None:
    refused = {"result": {"isError": True, "content": [{"type": "text", "text": "bad role"}]}}
    with pytest.raises(ValueError, match="bad role"):
        StartupJobs().fetch(StubHttp([refused]), {"queries": ["x"]})
