"""Sites found by `find-sites` in December 2026, each read from a saved live response."""

from __future__ import annotations

import pytest
from helpers import StubHttp, fixture, fixture_text

from scrapers.sources.base import field_changes
from scrapers.sources.freshremoteroles import URL, FreshRemoteRoles
from scrapers.sources.remotely import Remotely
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
