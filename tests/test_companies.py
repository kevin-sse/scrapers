"""The company list (`_companies` and friends), discovery, and ATS sites polling from it."""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from typing import Any

from helpers import StubHttp, fixture_text
from test_run import DEFAULT, JOBS, NOW, OWN, TZ, row, sheets, status

from scrapers import companies
from scrapers.companies import COLD, DEAD, HOT, WARM, Company, Registry
from scrapers.core.criteria import resolve
from scrapers.core.fake_sheets import FakeSheets
from scrapers.discovery import TSJ_LIST, TSJ_US_REMOTE, ats_links, discover
from scrapers.http import HttpError
from scrapers.run import SOURCES, run

GONE = HttpError("https://x", 404)


def gh_board(*titles: str) -> dict[str, Any]:
    return {
        "jobs": [
            {
                "id": n,
                "title": t,
                "absolute_url": f"https://job-boards.greenhouse.io/x/jobs/{n}",
                "location": {"name": "Remote - US"},
                "first_published": "2026-12-01T10:00:00-05:00",
                "content": "",
                "company_name": "X",
            }
            for n, t in enumerate(titles, 1)
        ]
    }


def listed(*slugs: str) -> Registry:
    reg = Registry()
    for s in slugs:
        reg.add(Company("greenhouse", s))
    reg.new_companies.clear()
    return reg


def test_tier_follows_what_the_board_last_posted() -> None:
    reg = listed("a")
    tiers = []
    for status_, jobs, matches in [("ok", 5, 1), ("ok", 5, 0), ("ok", 0, 0), ("error", 0, 0)]:
        reg.record("greenhouse", "a", status_, jobs, matches, NOW)
        tiers.append(reg.state[("greenhouse", "a")].tier)
    assert tiers == [HOT, WARM, COLD, COLD]  # a timeout never moves a board
    for _ in range(3):
        reg.record("greenhouse", "a", "gone", 0, 0, NOW)
    assert reg.state[("greenhouse", "a")].tier == DEAD


def test_due_puts_hot_boards_first_and_waits_out_each_tier() -> None:
    reg = listed("hot", "warm", "cold", "dead", "new")
    for slug, tier, hours_ago in [("hot", HOT, 1), ("warm", WARM, 23), ("cold", COLD, 24)]:
        reg.state[("greenhouse", slug)] = companies.State(tier, NOW - timedelta(hours=hours_ago))
    reg.state[("greenhouse", "dead")] = companies.State(DEAD, NOW - timedelta(days=89))
    assert [c.slug for c in reg.due("greenhouse", NOW, 10)] == ["hot", "new", "warm"]
    assert [c.slug for c in reg.due("greenhouse", NOW, 1)] == ["hot"]
    later = NOW + timedelta(days=7)
    assert {c.slug for c in reg.due("greenhouse", later, 10)} == {
        "hot",
        "warm",
        "cold",
        "dead",
        "new",
    }


def test_disabled_rows_are_not_polled() -> None:
    reg = Registry()
    reg.add(Company("lever", "off", enabled=False))
    assert reg.due("lever", NOW, 10) == []


def test_the_list_round_trips_through_the_sheet() -> None:
    fake = FakeSheets()
    fake.book(OWN)
    reg = companies.load(fake, OWN)
    reg.add(Company("ashby", "Ramp", "Ramp", source="hn", added_at="x"))
    reg.record("ashby", "ramp", "ok", 4, 2, NOW)
    reg.reject("lever", "bigco", "yc", "500 open jobs", NOW - timedelta(days=100))
    reg.reject("lever", "newco", "yc", "no such board", NOW)
    companies.save(fake, OWN, reg)
    companies.save(fake, OWN, companies.load(fake, OWN))  # nothing new: no duplicate rows

    again = companies.load(fake, OWN)
    assert len(fake.grid(OWN, companies.COMPANIES)) == 2
    assert again.companies[("ashby", "ramp")].company == "Ramp"
    state = again.state[("ashby", "ramp")]
    assert (state.tier, state.jobs, state.matches, state.last_match_at) == (HOT, 4, 2, NOW)
    assert again.has("lever", "newco", NOW)
    assert not again.has("lever", "bigco", NOW)  # rejections expire after 90 days


def test_ats_links_reads_each_link_form() -> None:
    text = (
        "https://boards.greenhouse.io/embed/job_board?for=acme "
        "https://job-boards.greenhouse.io/beta/jobs/1 "
        '<a href="https:&#x2F;&#x2F;jobs.lever.co&#x2F;gamma&#x2F;9"> '
        "https://jobs.ashbyhq.com/Delta%20Co/abc https://jobs.eu.lever.co/euonly "
        "https://boards.greenhouse.io/embed https://acme-co.applytojob.com/apply/x1/Dev "
        "https://recruiting.paylocity.com/recruiting/jobs/All/76bcc424-026d-4675-ae29-6b7421f8fb19/Co"
    )
    assert list(ats_links(text)) == [
        ("greenhouse", "acme"),
        ("greenhouse", "beta"),
        ("lever", "gamma"),
        ("ashby", "Delta Co"),
        ("jazzhr", "acme-co"),
        ("paylocity", "76bcc424-026d-4675-ae29-6b7421f8fb19"),
    ]


def discovery_sheet() -> FakeSheets:
    fake = sheets([])
    links = [
        "https://job-boards.greenhouse.io/small/jobs/1",
        "https://job-boards.greenhouse.io/big/jobs/2",
        "https://job-boards.greenhouse.io/oldco/jobs/3",
        "https://job-boards.greenhouse.io/known/jobs/4",
    ]
    fake.put_tab(
        JOBS,
        "2026-12-04",
        [["job_id", "company", "job_url", "apply_links"]]
        + [[str(n), f"Co {n}", "", link] for n, link in enumerate(links)],
    )
    return fake


def test_discovery_adds_small_boards_and_rejects_big_or_missing_ones() -> None:
    fake = discovery_sheet()
    reg = listed("known")
    http = StubHttp(
        [{"hits": []}, [], "", "", gh_board("Software Engineer"), gh_board("a", "b", "c"), GONE]
    )
    rules = resolve(DEFAULT, "")
    counts = discover(fake, JOBS, reg, http, SOURCES, rules, {"max_open_jobs": 2}, NOW)

    assert (
        counts
        == "candidates 3 (jobs 3, hn 0, yc 0, tsj 0, pages 0) · checked 3 · added 1 · rejected 2"
    )
    assert [c.slug for c in reg.new_companies] == ["small"]
    assert reg.state[("greenhouse", "small")].tier == HOT
    assert [(r[1], r[4]) for r in reg.new_rejected] == [
        ("big", "3 open jobs (limit 2)"),
        ("oldco", "no such board"),
    ]


def test_yc_guesses_try_each_ats_until_one_has_a_board() -> None:
    yc = {
        "name": "Newco",
        "slug": "newco",
        "website": "https://www.newco.ai",
        "team_size": 12,
        "launched_at": datetime(2024, 1, 1, tzinfo=UTC).timestamp(),
        "regions": ["Remote", "United States of America"],
    }
    old = {**yc, "slug": "oldco", "launched_at": 0}
    http = StubHttp([{"hits": []}, [yc, old], "", "", GONE, GONE, {"jobs": []}])
    reg = Registry()
    counts = discover(FakeSheets(), JOBS, reg, http, SOURCES, resolve(DEFAULT, ""), {}, NOW)
    assert "yc 1" in counts and "added 1" in counts
    assert [(c.ats, c.slug, c.company, c.source) for c in reg.new_companies] == [
        ("ashby", "newco", "Newco", "yc")
    ]
    assert reg.state[("ashby", "newco")].tier == COLD


def test_that_startup_job_offers_companies_with_matching_titles() -> None:
    page = fixture_text("thatstartupjob.html")
    http = StubHttp([{"hits": []}, [], page, "", "", GONE, GONE, {"jobs": []}])
    reg = Registry()
    counts = discover(FakeSheets(), JOBS, reg, http, SOURCES, resolve(DEFAULT, ""), {}, NOW)
    assert "tsj 1" in counts  # the marketing and program-manager cards are not candidates
    assert http.requests[3] == (TSJ_LIST, {"f": TSJ_US_REMOTE, "page": "2"})
    assert [(c.ats, c.slug, c.source) for c in reg.new_companies] == [("ashby", "newco", "tsj")]


def test_one_discovery_source_down_does_not_stop_the_others() -> None:
    http = StubHttp([HttpError("https://hn", 503), [], "", ""])
    counts = discover(FakeSheets(), JOBS, Registry(), http, SOURCES, resolve(DEFAULT, ""), {}, NOW)
    assert "hn failed" in counts and "yc 0" in counts


def test_ats_site_moves_listed_boards_into_the_company_list_and_polls_by_tier() -> None:
    criteria = json.dumps({"source": {"boards": ["match", "nomatch"]}})
    fake = sheets([row("greenhouse", criteria=criteria, every="12")])
    http = StubHttp([gh_board("Software Engineer"), gh_board("Sales Lead")])
    assert run(fake, JOBS, OWN, http, TZ, now=NOW) == 0

    reg = companies.load(fake, OWN)
    assert {c.slug: c.source for c in reg.companies.values()} == {
        "match": "criteria",
        "nomatch": "criteria",
    }
    assert {k[1]: s.tier for k, s in reg.state.items()} == {"match": HOT, "nomatch": WARM}

    # 12 h on, only the board with matching jobs is due again.
    http = StubHttp([gh_board("Software Engineer")])
    assert run(fake, JOBS, OWN, http, TZ, now=NOW + timedelta(hours=12)) == 0
    assert [r[0].rsplit("/", 2)[1] for r in http.requests] == ["match"]
    assert len(fake.grid(OWN, companies.COMPANIES)) == 3  # moved once, not again


def test_every_due_board_gone_still_records_the_misses() -> None:
    criteria = json.dumps({"source": {"boards": ["oldco"]}})
    fake = sheets([row("greenhouse", criteria=criteria)])
    assert run(fake, JOBS, OWN, StubHttp([GONE]), TZ, now=NOW) == 1
    assert companies.load(fake, OWN).state[("greenhouse", "oldco")].fails == 1
    assert status(fake)["greenhouse"]["status"] == "error"


def test_discovery_row_runs_weekly_and_saves_what_it_found() -> None:
    fake = discovery_sheet()
    fake.put_tab(
        JOBS, "2026-12-04", [["job_id", "apply_links"], ["1", "https://jobs.lever.co/acme/1"]]
    )
    lever_job = {"id": "1", "text": "Engineer", "hostedUrl": "https://jobs.lever.co/acme/1"}
    fake_rows = [row("discovery", every="168")]
    fake.put_tab(JOBS, "Scrapers", fake.grid(JOBS, "Scrapers") + fake_rows)
    http = StubHttp([{"hits": []}, [], "", "", [lever_job]])
    assert run(fake, JOBS, OWN, http, TZ, now=NOW) == 0
    assert "added 1" in status(fake)["discovery"]["last_counts"]
    assert companies.load(fake, OWN).companies[("lever", "acme")].source == "jobs"


def test_overlapping_runs_do_not_list_a_board_twice() -> None:
    fake = FakeSheets()
    fake.book(OWN)
    first, second = companies.load(fake, OWN), companies.load(fake, OWN)
    for reg in (first, second):
        reg.add(Company("lever", "acme"))
        reg.reject("lever", "bigco", "hn", "500 open jobs", NOW)
        companies.save(fake, OWN, reg)
    assert len(fake.grid(OWN, companies.COMPANIES)) == 2
    assert len(fake.grid(OWN, companies.REJECTED)) == 2


def test_discovery_pages_offer_the_boards_they_link_to() -> None:
    page = fixture_text("impactengine.html")
    http = StubHttp([{"hits": []}, [], "", page, GONE, GONE])
    reg = Registry()
    counts = discover(FakeSheets(), JOBS, reg, http, SOURCES, resolve(DEFAULT, ""), {}, NOW)
    assert "pages 2" in counts
    assert http.requests[3] == ("https://www.theimpactengine.com/jobs", None)


def test_discovery_opens_paylocity_jobs_to_learn_the_board_unless_its_row_is_off() -> None:
    guid = "76bcc424-026d-4675-ae29-6b7421f8fb19"
    job = "https://recruiting.paylocity.com/Recruiting/Jobs/Details/4725032"
    for enabled in ("TRUE", "FALSE"):
        fake = sheets([])
        fake.put_tab(JOBS, "2026-12-04", [["job_id", "apply_links"], ["1", job]])
        rows = [row("discovery", every="168"), row("paylocity", enabled=enabled, every="24")]
        fake.put_tab(JOBS, "Scrapers", fake.grid(JOBS, "Scrapers") + rows)
        board = fixture_text("paylocity.html")
        replies: list[Any] = [{"hits": []}, [], "", ""]
        if enabled == "TRUE":
            replies = [f"PrivacyPolicy/List?key={guid}", *replies, board, board]
        http = StubHttp(replies)
        assert run(fake, JOBS, OWN, http, TZ, now=NOW) == 0
        found = ("paylocity", guid) in companies.load(fake, OWN).companies
        assert found == (enabled == "TRUE")
        assert (job in [r[0] for r in http.requests]) == found
