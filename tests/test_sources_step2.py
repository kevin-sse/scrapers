"""Step 2 sites, each read from a saved live response."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from helpers import StubHttp, fixture, fixture_text

from scrapers.http import HttpError
from scrapers.sources.ashby import Ashby
from scrapers.sources.base import Source, board_list, field_changes, utc_datetime
from scrapers.sources.builtin import BuiltIn
from scrapers.sources.greenhouse import Greenhouse
from scrapers.sources.himalayas import Himalayas
from scrapers.sources.jobicy import Jobicy
from scrapers.sources.lever import Lever
from scrapers.sources.remoterocketship import RemoteRocketship, page_url
from scrapers.sources.workingnomads import WorkingNomads
from scrapers.sources.wwr import WeWorkRemotely


def cases() -> list[tuple[Source, list[Any], dict[str, Any]]]:
    return [
        (Himalayas(), [fixture("himalayas.json"), {"jobs": []}], {"queries": ["a"]}),
        (Jobicy(), [fixture("jobicy.json")], {}),
        (WorkingNomads(), [fixture("workingnomads.json")], {}),
        (
            WeWorkRemotely(),
            [fixture_text("wwr.xml")],
            {"feeds": ["remote-full-stack-programming-jobs"]},
        ),
        (Greenhouse(), [fixture("greenhouse.json")], {"boards": ["chainguard"]}),
        (Lever(), [fixture("lever.json")], {"boards": {"bellese": "Bellese"}}),
        (Ashby(), [fixture("ashby.json")], {"boards": {"ramp": "Ramp"}}),
        (RemoteRocketship(), [fixture_text("remoterocketship.html")], {"max_pages": 1}),
        (BuiltIn(), [fixture_text("builtin.html")], {"max_pages": 1}),
    ]


def test_saved_responses_match_each_sources_field_lists() -> None:
    for source, pages, options in cases():
        result = source.fetch(StubHttp(pages), options)
        assert result.jobs, source.name
        assert field_changes(source, result) == ([], []), source.name


def test_every_job_has_the_contract_basics() -> None:
    for source, pages, options in cases():
        for job in source.fetch(StubHttp(pages), options).jobs:
            assert job.site == source.name
            assert job.job_id and job.title and job.job_url.startswith("https://")
            assert job.job_url in job.apply_links or job.apply_links[0] == job.job_url


def himalayas_page(age_days: float) -> dict[str, Any]:
    posted = datetime.now(UTC).timestamp() - age_days * 86400
    return {"jobs": [{**item, "pubDate": posted} for item in fixture("himalayas.json")["jobs"]]}


def test_himalayas_reads_until_an_empty_page() -> None:
    http = StubHttp([himalayas_page(1), {"jobs": []}])
    result = Himalayas().fetch(http, {"queries": ["backend engineer"], "max_pages": 3})
    assert [r[1]["page"] for r in http.requests if r[1]] == ["1", "2"]
    assert http.requests[0][1] is not None and http.requests[0][1]["country"] == "US"
    assert all(j.job_id.startswith("him-") and j.work_mode == "remote" for j in result.jobs)


def test_himalayas_stops_at_a_page_of_old_jobs_only() -> None:
    mixed = himalayas_page(20)
    mixed["jobs"][0] = himalayas_page(2)["jobs"][0]  # results are only roughly newest first
    http = StubHttp([mixed, himalayas_page(8)])
    result = Himalayas().fetch(http, {"queries": ["web developer"]})
    assert len(http.requests) == 2
    assert not any("cap hit" in n for n in result.notes)


def test_himalayas_searches_two_spellings_of_a_title_once() -> None:
    queries = [
        "Full-Stack",
        "fullstack",
        "back end engineer",
        "backend engineer",
        "backend developer",
    ]
    http = StubHttp([himalayas_page(8) for _ in range(3)])
    result = Himalayas().fetch(http, {"queries": queries})
    sent = [r[1]["q"] for r in http.requests if r[1]]
    assert sent == ["fullstack", "backend engineer", "backend developer"]
    assert set(result.searched) == set(queries)  # each keeps its own count in the sheet


def test_jobicy_follows_the_cursor_and_is_complete_at_the_end() -> None:
    first = {**fixture("jobicy.json"), "hasMore": True, "nextCursor": "abc"}
    http = StubHttp([first, {**fixture("jobicy.json"), "jobs": []}])
    result = Jobicy().fetch(http, {})
    assert http.requests[1][1] is not None and http.requests[1][1]["cursor"] == "abc"
    assert result.complete
    job = result.jobs[0]
    assert job.job_id == "jcy-167777"
    assert job.salary == "180,880–342,000 USD yearly"
    assert {c for p in job.places for c in p.countries} == {"GB", "US"}


def test_working_nomads_puts_the_company_page_in_job_url() -> None:
    http = StubHttp([fixture("workingnomads.json")])
    http.redirects["https://www.workingnomads.com/job/go/2068767/"] = "https://lemon.io/jobs/1"
    result = WorkingNomads().fetch(http, {})
    job = next(j for j in result.jobs if j.job_id == "wn-2068767")
    assert job.job_url == "https://lemon.io/jobs/1"
    assert job.apply_links == [
        "https://lemon.io/jobs/1",
        "https://www.workingnomads.com/job/go/2068767/",
    ]
    assert all(j.places[0].work_mode == "remote" for j in result.jobs)
    assert len(result.jobs) == 3  # the non-Development job is left out


def test_wwr_reads_each_feed_and_splits_company_and_title() -> None:
    feeds = ["remote-full-stack-programming-jobs", "remote-back-end-programming-jobs"]
    http = StubHttp([fixture_text("wwr.xml"), fixture_text("wwr.xml")])
    result = WeWorkRemotely().fetch(http, {"feeds": feeds})
    assert [r[0].rsplit("/", 1)[1] for r in http.requests] == [f + ".rss" for f in feeds]
    assert len(result.jobs) == 4  # the second feed repeats the first: no duplicates
    job = result.jobs[0]
    assert (job.company, job.title) == ("Mercury", "Senior Risk Strategist")
    assert job.posted_at is not None and result.oldest_posted is not None


def test_board_list_forms() -> None:
    assert board_list({"boards": ["a", " b "]}) == [("a", ""), ("b", "")]
    assert board_list({"boards": {"ramp": "Ramp"}}) == [("ramp", "Ramp")]
    with pytest.raises(ValueError):
        board_list({"boards": "ramp"})


def test_a_board_that_is_gone_does_not_fail_the_site() -> None:
    http = StubHttp([HttpError("https://x", 404), fixture("greenhouse.json")])
    result = Greenhouse().fetch(http, {"boards": ["oldco", "chainguard"]})
    assert result.jobs and result.complete
    assert "boards gone: oldco" in result.notes


def test_every_board_gone_is_an_error() -> None:
    with pytest.raises(ValueError):
        Greenhouse().fetch(StubHttp([HttpError("https://x", 404)]), {"boards": ["oldco"]})


def test_lever_and_ashby_take_company_names_from_the_list() -> None:
    lv = Lever().fetch(StubHttp([fixture("lever.json")]), {"boards": {"bellese": "Bellese"}})
    assert lv.jobs[0].company == "Bellese"
    assert lv.jobs[0].salary == "108,700–125,300 USD per year"
    ab = Ashby().fetch(StubHttp([fixture("ashby.json")]), {"boards": {"ramp": "Ramp"}})
    assert ab.jobs[0].title == "Software Engineer, Security, Cloud"  # trimmed
    assert ab.jobs[0].work_mode == "hybrid"  # workplaceType, not isRemote


def test_remote_rocketship_prefers_the_company_posting() -> None:
    result = RemoteRocketship().fetch(
        StubHttp([fixture_text("remoterocketship.html")]), {"max_pages": 1}
    )
    job = result.jobs[0]
    assert job.job_id == "rr-21021477"
    assert job.job_url.startswith("https://ats.rippling.com/")
    assert job.apply_links[1].startswith("https://www.remoterocketship.com/publicjobs/")


def test_remote_rocketship_page_change_is_an_error() -> None:
    with pytest.raises(ValueError, match="page changed"):
        RemoteRocketship().fetch(StubHttp(["<html></html>"]), {})


def test_remote_rocketship_page_url_sets_the_page() -> None:
    assert "page=2" in page_url("https://www.remoterocketship.com/?page=1&sort=DateAdded", 2)


def test_builtin_reads_cards() -> None:
    result = BuiltIn().fetch(StubHttp([fixture_text("builtin.html")]), {"max_pages": 1})
    job = result.jobs[0]
    assert job.job_id == "bi-12880571"
    assert job.company == "Wasabi Technologies"
    assert job.salary == "125K-140K Annually"
    assert job.location == "Canada / United States of America"
    assert job.posted_at is not None


def test_builtin_reads_a_recorded_search_page_by_page() -> None:
    http = StubHttp([fixture_text("builtin.html")] * 2)
    BuiltIn().fetch(
        http, {"url": "https://builtin.com/jobs/remote?search=full+stack&page=4", "max_pages": 2}
    )
    assert [r[0] for r in http.requests] == [
        "https://builtin.com/jobs/remote?search=full+stack",
        "https://builtin.com/jobs/remote?search=full+stack&page=2",
    ]
    with pytest.raises(ValueError, match="must be a search on"):
        BuiltIn().fetch(StubHttp([]), {"url": "https://example.com/jobs"})


def test_builtin_page_without_cards_reports_a_change() -> None:
    source = BuiltIn()
    result = source.fetch(StubHttp(["<html>redesigned</html>"]), {})
    assert "job-card" in field_changes(source, result)[0]


def test_unix_times() -> None:
    assert utc_datetime(1796421930926) == utc_datetime(1796421930.926)
    assert utc_datetime(True) is None


@pytest.mark.parametrize(
    ("label", "days"),
    [
        ("3 Days Ago", 3),
        ("Reposted 21 Hours Ago", 0),
        ("Reposted Yesterday", 1),
        ("One Month Ago", 30),
        ("Reposted An Hour Ago", 0),
        ("Soon", None),
    ],
)
def test_builtin_reads_every_age_label(label: str, days: int | None) -> None:
    from scrapers.sources.builtin import _age_days

    assert _age_days(f"<span>{label}</span>") == days


def test_builtin_work_mode_labels() -> None:
    from scrapers.sources.builtin import _mode

    labels = [
        "Remote",
        "Remote or Hybrid",
        "In-Office or Remote",
        "Hybrid",
        "In-Office",
        "Mid level",
    ]
    assert [_mode(x) for x in labels] == ["remote", "remote", "remote", "hybrid", "onsite", None]


KEYS = {"ADZUNA_APP_ID": "id1", "ADZUNA_APP_KEY": "key1"}


def test_adzuna_searches_titles_with_its_key_and_credits_itself() -> None:
    from scrapers.sources.adzuna import Adzuna

    source = Adzuna(KEYS)
    http = StubHttp([fixture("adzuna.json")])
    result = source.fetch(http, {"queries": ["software engineer"], "max_pages": 2})
    url, params = http.requests[0]
    assert url.endswith("/jobs/us/search/1") and params is not None
    assert (params["title_only"], params["what_and"], params["sort_by"]) == (
        "software engineer",
        "remote",
        "date",
    )
    assert len(http.requests) == 1  # a short page is the last one
    assert field_changes(source, result) == ([], [])
    first, second = result.jobs
    assert (first.job_id, first.site, first.title) == (
        "adz-4993512345",
        "adzuna",
        "Senior Software Engineer (Remote)",
    )
    assert first.work_mode == "remote" and first.places[0].countries == {"US"}
    assert first.salary == "150,000–180,000 USD yearly"
    assert second.work_mode == "hybrid"
    assert second.salary == ""  # Adzuna's own estimate is left out


def test_adzuna_without_keys_is_an_error() -> None:
    from scrapers.sources.adzuna import Adzuna

    with pytest.raises(ValueError, match="ADZUNA_APP_ID"):
        Adzuna({}).fetch(StubHttp([]), {"queries": ["x"]})


def test_hn_reads_the_newest_hiring_thread_into_one_job_per_role() -> None:
    from scrapers.sources.hn import HackerNews

    http = StubHttp([fixture("hn_search.json"), fixture("hn_thread.json")])
    source = HackerNews()
    result = source.fetch(http, {"threads": 1})
    assert http.requests[1][0].endswith("/items/901")  # the "wants to be hired" thread is skipped
    assert field_changes(source, result) == ([], [])
    by_title = {j.title: j for j in result.jobs}
    acme = by_title["Senior Software Engineer"]
    assert (acme.company, acme.work_mode, acme.salary) == ("Acme", "remote", "$170k-$210k")
    assert acme.job_url == "https://jobs.ashbyhq.com/acme/123"
    assert acme.places[0].countries == {"US"} and str(acme.posted_at) == "2026-12-01"
    # "Multiple roles" headers: roles come from the body; requirement lines are not roles.
    beta = [j for j in result.jobs if j.company == "Beta Corp"]
    assert [j.title for j in beta] == ["Backend Engineer", "Product Designer"]
    assert beta[0].work_mode == "onsite"
    assert beta[0].job_url == "https://news.ycombinator.com/item?id=1002"
    gamma = [j.title for j in result.jobs if j.company == "Gamma"]
    assert gamma == ["Staff Engineer", "Data Engineer", "SRE"]
    assert len({j.job_id for j in result.jobs}) == len(result.jobs) == 6  # chatter is not a job


def test_hn_without_a_hiring_thread_is_an_error() -> None:
    from scrapers.sources.hn import HackerNews

    with pytest.raises(ValueError, match="no 'Who is hiring"):
        HackerNews().fetch(StubHttp([{"hits": []}]), {})


def test_hn_role_lists_split_but_bracketed_commas_stay() -> None:
    from scrapers.sources.hn import split_roles

    assert split_roles("Senior Engineer (React, TypeScript)") == [
        "Senior Engineer (React, TypeScript)"
    ]
    assert split_roles("Senior Engineer, Platform") == ["Senior Engineer, Platform"]
    assert split_roles("Backend, Frontend (Vue, TS), SRE") == [
        "Backend",
        "Frontend (Vue, TS)",
        "SRE",
    ]
    assert split_roles("Mobile Engineer + Backend Engineer") == [
        "Mobile Engineer",
        "Backend Engineer",
    ]


def test_jobgether_posts_a_us_remote_search_and_reads_each_job() -> None:
    from scrapers.sources.jobgether import Jobgether

    http = StubHttp([fixture("jobgether.json")])
    source = Jobgether()
    result = source.fetch(http, {"queries": ["software engineer"], "max_pages": 3})
    assert http.bodies == [
        {
            "keyword": "software engineer",
            "locations": ["united-states"],
            "remoteType": "full-remote",
            "sort": "date",
            "limit": 25,
            "page": 1,
        }
    ]  # hasMore false: no second page
    assert field_changes(source, result) == ([], [])
    first, _, third = result.jobs
    assert (first.job_id, first.company, first.salary) == (
        "jg-6b1a9b9e0665d890264089a4",
        "Roche",
        "144,000–268,000 USD yearly",
    )
    assert first.work_mode == "remote" and first.places[0].countries == {"US"}
    assert first.job_url.startswith("https://jobgether.com/offer/")
    assert (third.work_mode, third.salary) == ("hybrid", "")


def test_jobgether_stops_at_old_jobs_and_reports_a_page_limit() -> None:
    from scrapers.sources.jobgether import Jobgether

    def page(age_days: int) -> dict[str, Any]:
        posted = (datetime.now(UTC) - timedelta(days=age_days)).isoformat()
        jobs = [{**item, "postedAt": posted} for item in fixture("jobgether.json")["jobs"]]
        return {"jobs": jobs, "pagination": {"hasMore": True}}

    http = StubHttp([page(1), page(8)])
    done = Jobgether().fetch(http, {"queries": ["full stack"]})
    assert [b["page"] for b in http.bodies] == [1, 2]
    assert done.notes == []
    cut = Jobgether().fetch(StubHttp([page(1)]), {"queries": ["full stack"], "max_pages": 1})
    assert cut.notes == ["cap hit: 'full stack'"]


def test_jobright_reads_the_remote_jobs_page_data() -> None:
    from scrapers.sources.jobright import Jobright

    http = StubHttp([fixture_text("jobright.html")])
    source = Jobright()
    result = source.fetch(http, {})
    assert http.requests == [("https://jobright.ai/remote-jobs", None)]
    assert field_changes(source, result) == ([], [])
    first, _, third = result.jobs
    assert (first.job_id, first.company, first.salary) == (
        "jr-6b1aacb6e958dcd034884294",
        "CareFirst BlueCross BlueShield",
        "$99K/yr - $196K/yr",
    )
    assert first.job_url == "https://jobright.ai/jobs/info/6b1aacb6e958dcd034884294"
    assert first.work_mode == "remote" and first.places[0].countries == {"US"}
    assert str(first.posted_at) == "2026-12-10"
    assert (third.work_mode, third.salary) == ("hybrid", "")


def test_jobright_page_without_its_data_is_an_error() -> None:
    from scrapers.sources.jobright import Jobright

    with pytest.raises(ValueError, match="page changed"):
        Jobright().fetch(StubHttp(["<html>Just a moment...</html>"]), {})


def test_simplify_reads_the_curated_list_page_data() -> None:
    from scrapers.sources.simplify import URL, Simplify

    http = StubHttp([fixture_text("simplify.html")])
    source = Simplify()
    result = source.fetch(http, {})
    assert http.requests == [(URL, None)]
    assert field_changes(source, result) == ([], [])
    first, _ = result.jobs  # the third hit is a California office job: dropped
    assert first.job_id == "sim-c41dc0ea-fe28-4e17-823f-44700343a894"
    assert first.title == "Staff/Senior Machine Learning Engineer"
    assert first.company == "Tempus"
    assert first.job_url == "https://simplify.jobs/p/c41dc0ea-fe28-4e17-823f-44700343a894"
    assert first.work_mode == "remote"
    assert first.places[0].countries == frozenset({"US"})
    assert first.salary == "200,000–260,000 USD"  # no salary_period on this hit
    assert str(first.posted_at) == "2026-12-07"  # midnight UTC start_date is a bare date


def test_simplify_page_without_its_data_is_an_error() -> None:
    from scrapers.sources.simplify import Simplify

    with pytest.raises(ValueError, match="page changed"):
        Simplify().fetch(StubHttp(["<html>Just a moment...</html>"]), {})


def test_venturefizz_reads_remote_software_listings() -> None:
    from scrapers.sources.venturefizz import URL, VentureFizz

    http = StubHttp([fixture("venturefizz.json")])
    source = VentureFizz()
    result = source.fetch(http, {})
    assert http.requests == [
        (URL, {"per_page": "100", "job_listing_type": "86", "job_listing_category": "52,67"})
    ]
    assert field_changes(source, result) == ([], [])
    assert len(result.jobs) == 3
    first = result.jobs[0]
    assert first.job_id == "vf-41256"
    assert first.title == "Staff Software Engineer"
    assert first.company == "Cohere Health"
    assert first.work_mode == "remote"
    assert first.apply_links[0].startswith(
        "https://job-boards.greenhouse.io/coherehealth/jobs/8229981003"
    )
    assert str(first.posted_at) == "2026-12-10"
    assert result.oldest_posted is not None and result.oldest_posted.day == 9


def test_fourdayweek_reads_remote_us_engineering_jobs() -> None:
    from scrapers.sources.fourdayweek import PARAMS, URL, FourDayWeek

    http = StubHttp([fixture("fourdayweek.json")])
    source = FourDayWeek()
    result = source.fetch(http, {})
    assert http.requests == [(URL, PARAMS)]
    assert field_changes(source, result) == ([], [])
    first = result.jobs[0]
    assert first.job_id == "4dw-01a25334-97f7-769f-a59a-104dc938e4fc"
    assert first.title == "Staff Full-Stack Engineer"
    assert first.company == "Capital One"
    assert first.work_mode == "remote"
    assert first.salary == "244,700–335,100 USD yearly"  # the API gives cents
    assert str(first.posted_at) == "2026-12-07"  # 01:11 UTC is the evening before in Central


def test_fourdayweek_drops_jobs_without_a_us_remote_location() -> None:
    from scrapers.sources.fourdayweek import parse

    item = {"id": "x", "title": "Engineer", "url": "https://4dayweek.io/job/x"}
    item["locations"] = [{"country": "Germany", "work_arrangement": "remote"}]
    assert parse(item) is None


def test_remotefirstjobs_reads_country_from_matching_job_pages_only() -> None:
    from scrapers.sources.remotefirstjobs import FEED, RemoteFirstJobs

    job_link = (
        "https://remotefirstjobs.com/companies/openai/jobs/"
        "account-director-large-enterprise-amer-central-896909"
    )
    http = StubHttp([fixture_text("remotefirstjobs.xml"), fixture_text("remotefirstjobs_job.html")])
    source = RemoteFirstJobs()
    result = source.fetch(http, {"queries": ["Account Director"]})
    # One feed request, then only the one job page whose title matched.
    assert http.requests == [
        (FEED.format(feed="software-development"), None),
        (job_link, None),
    ]
    assert field_changes(source, result) == ([], [])
    [job] = result.jobs
    assert job.job_id == "rfj-896909"
    assert job.title == "Account Director, Large Enterprise (AMER - Central)"
    assert job.company == "OpenAI"
    assert job.work_mode == "remote"
    assert job.places[0].countries == frozenset({"US"})
    assert result.oldest_posted is not None


def test_remotefirstjobs_splits_company_from_the_last_at() -> None:
    from scrapers.sources.remotefirstjobs import split_title

    assert split_title("Engineer at Scale at Acme") == ("Engineer at Scale", "Acme")
    assert split_title("Engineer") == ("Engineer", "")


def test_a16z_reads_the_filtered_portfolio_jobs_page() -> None:
    from scrapers.sources.a16z import PARAMS, URL, A16z

    http = StubHttp([fixture_text("a16z.html")])
    source = A16z()
    result = source.fetch(http, {})
    assert http.requests == [(URL, PARAMS)]
    assert field_changes(source, result) == ([], [])
    assert len(result.jobs) == 5
    first = result.jobs[0]
    assert first.job_id == "a16z-mn7cmg2ndgkcydw9hwzm3kthcs8ks584"
    assert first.company == "Pinterest"
    assert first.job_url == "https://www.pinterestcareers.com/jobs/?gh_jid=8464429"
    assert first.salary.startswith("USD 268,084")
    assert result.notes == ["total 353"]


def test_a16z_page_that_ignored_the_filter_is_an_error() -> None:
    from scrapers.sources.a16z import A16z

    page = fixture_text("a16z.html").replace("country:us", "country:any")
    with pytest.raises(ValueError, match="filter not applied"):
        A16z().fetch(StubHttp([page]), {})


def test_greylock_keeps_remote_jobs_with_their_countries() -> None:
    from scrapers.sources.greylock import URL, Greylock

    http = StubHttp([fixture_text("greylock.html")])
    source = Greylock()
    result = source.fetch(http, {})
    assert http.requests == [(URL, None)]
    assert field_changes(source, result) == ([], [])
    # The fifth job's work mode is "unknown", so it is dropped.
    assert [j.title for j in result.jobs][-1] == "Technical Support Engineer"
    assert len(result.jobs) == 4
    first, _, no_place, singapore = result.jobs
    assert first.company == "Braintrust Data"
    assert first.job_url.startswith("https://jobs.ashbyhq.com/Braintrust/")
    assert "utm_source" not in first.job_url
    assert str(first.posted_at) == "2026-12-10"  # a bare date, not shifted to Central
    assert first.places[0].countries == frozenset({"US"})
    assert not no_place.places[0].countries  # "Remote" with no country
    assert singapore.places[0].countries == frozenset({"SG"})


def test_topstartups_reads_cards_for_each_phrase_once() -> None:
    from datetime import UTC, datetime, timedelta

    from scrapers.core.clock import sheet_date
    from scrapers.sources.topstartups import URL, TopStartups

    page = fixture_text("topstartups.html")
    http = StubHttp([page, page])
    source = TopStartups()
    result = source.fetch(http, {"queries": ["software engineer", "backend"]})
    assert http.requests == [
        (URL, {"role": "software engineer", "job_location": "Remote"}),
        (URL, {"role": "backend", "job_location": "Remote"}),
    ]
    assert field_changes(source, result) == ([], [])
    assert len(result.jobs) == 5  # the second page repeats the same cards
    samsara = next(j for j in result.jobs if j.company == "Samsara")
    assert samsara.title == "Staff Software Engineer"
    assert samsara.job_url.endswith("/roles/8064742?gh_jid=8064742")
    assert samsara.location == "Remote - US"
    assert samsara.places[0].countries == frozenset({"US"})
    today = sheet_date(datetime.now(UTC))
    assert samsara.posted_at == today - timedelta(days=2)


def test_topstartups_relative_dates() -> None:
    from datetime import date

    from scrapers.sources.topstartups import posted_on

    today = date(2026, 12, 10)
    assert posted_on("2 days ago", today) == date(2026, 12, 8)
    assert posted_on("5 hours ago", today) == today
    assert posted_on("1 week ago", today) == date(2026, 12, 3)
    assert posted_on("yesterday", today) == date(2026, 12, 9)
    assert posted_on("soon", today) is None


def test_topstartups_title_drops_the_new_badge() -> None:
    from scrapers.sources.topstartups import cards

    page = (
        '<div id="item-card-filter"><a href ="https://x.test/job" target="_blank">'
        '<h5 id="job-title">Backend Engineer, APINew</h5></a></div>'
    )
    assert cards(page)[0]["title"] == "Backend Engineer, API"


def _rfj_feed_with_one_match() -> str:
    return fixture_text("remotefirstjobs.xml")


def test_remotefirstjobs_skips_a_failed_page_and_reports_it() -> None:
    from scrapers.sources.remotefirstjobs import RemoteFirstJobs

    pages: list[Any] = [_rfj_feed_with_one_match(), HttpError("https://x", 500)]
    pages.append(fixture_text("remotefirstjobs_job.html"))
    result = RemoteFirstJobs().fetch(
        StubHttp(pages), {"queries": ["Account Director", "People Performance"]}
    )
    assert "failed 1" in result.notes[0]
    assert len(result.jobs) >= 1


def test_remotefirstjobs_page_without_jobposting_is_skipped_not_guessed() -> None:
    from scrapers.sources.remotefirstjobs import RemoteFirstJobs

    pages = [_rfj_feed_with_one_match(), "<html>no data</html>"]
    with pytest.raises(ValueError, match="no JobPosting"):
        RemoteFirstJobs().fetch(StubHttp(pages), {"queries": ["Account Director"]})


def test_remotefirstjobs_needs_phrases_and_caps_pages() -> None:
    from scrapers.sources.remotefirstjobs import RemoteFirstJobs

    with pytest.raises(ValueError, match="search phrases"):
        RemoteFirstJobs().fetch(StubHttp([_rfj_feed_with_one_match()]), {})
    http = StubHttp([_rfj_feed_with_one_match(), fixture_text("remotefirstjobs_job.html")])
    result = RemoteFirstJobs().fetch(http, {"queries": ["a"], "max_pages": 1})
    assert len(http.requests) == 2  # the feed and one page, though every title matches "a"
    assert result.notes == ["pages 1, failed 0, no data 0"]


def test_a16z_counts_only_the_remote_part_of_mixed_locations() -> None:
    from scrapers.sources.a16z import _places

    assert _places("NYC; Remote - Canada")[0].countries == frozenset({"CA"})
    assert _places("San Francisco, CA, US; Remote, US")[0].countries == frozenset({"US"})


def test_nextflight_restores_dollar_strings() -> None:
    from scrapers.sources import nextflight

    page = 'self.__next_f.push([1,"{\\"jobs\\":[{\\"salary\\":\\"$$150K\\"}]}"])'
    data = nextflight.object_at(nextflight.payload(page), '{"jobs"')
    assert data["jobs"][0]["salary"] == "$150K"


def test_dynamitejobs_reads_the_category_page_state() -> None:
    from scrapers.sources.dynamitejobs import URL, DynamiteJobs

    http = StubHttp([fixture_text("dynamitejobs.html")])
    source = DynamiteJobs()
    result = source.fetch(http, {})
    assert http.requests == [(URL, None)]
    assert field_changes(source, result) == ([], [])
    assert len(result.jobs) == 5
    first = result.jobs[0]
    assert first.job_id == "dyn-2TFvoMNxzEzPf6a7bSNp"
    assert result.oldest_posted == utc_datetime(1796875823291)  # the last item's time
    assert first.company == "Reddit"
    assert first.job_url.startswith("https://dynamitejobs.com/company/reddit/remote-job/")
    assert first.places[0].countries == frozenset({"US"})
    assert first.salary == "194,600–272,400 USD yearly"
    assert result.jobs[1].salary == "45–50 USD hourly"
    assert result.jobs[2].places[0].countries == frozenset({"PH"})
    assert result.jobs[3].salary == ""  # not public


def test_djangojobs_reads_feed_fields() -> None:
    from scrapers.sources.djangojobs import URL, DjangoJobs

    http = StubHttp([fixture_text("djangojobs.xml")])
    source = DjangoJobs()
    result = source.fetch(http, {})
    assert http.requests == [(URL, None)]
    assert field_changes(source, result) == ([], [])
    assert len(result.jobs) == 5
    first, toronto, delhi, seattle, _ = result.jobs
    assert first.job_id == "dj-net-306"
    assert first.title == "Senior ML Engineer (Remote, Full-Time) [HR231]"
    assert first.company == "Smart Working"
    assert first.work_mode == "remote"
    assert not toronto.places[0].countries  # a bare city: unknown, so the row drops unknowns
    assert delhi.work_mode == "onsite"
    assert seattle.title == "Sr. Software Engineer | Framework"
    assert str(first.posted_at) == "2026-12-10"


def test_topstartups_page_without_cards_is_an_error_unless_empty() -> None:
    from scrapers.sources.topstartups import TopStartups

    with pytest.raises(ValueError, match="no job cards"):
        TopStartups().fetch(StubHttp(["<html>new layout</html>"]), {"queries": ["a"]})
    empty = '<p id="count_results">0 jobs</p>'
    result = TopStartups().fetch(StubHttp([empty]), {"queries": ["a"]})
    assert result.jobs == [] and result.complete


def test_topstartups_hybrid_card_is_not_remote_and_a_day_ago_parses() -> None:
    from datetime import date

    from scrapers.sources.topstartups import parse, posted_on

    assert posted_on("a day ago", date(2026, 12, 10)) == date(2026, 12, 9)
    card = {"title": "Engineer", "apply_url": "https://x.test/j", "card_id": "1"}
    job = parse({**card, "location": "Hybrid - New York, NY"}, None)
    assert job is not None and job.work_mode == "hybrid"


def test_djangojobs_keeps_items_without_a_company() -> None:
    from scrapers.sources.djangojobs import parse

    item = {"title": "Engineer", "link": "https://djangojobs.net/jobs/x", "guid": "/jobs/id/9"}
    job = parse(item, None)
    assert job is not None and job.title == "Engineer"


def test_dynamitejobs_lowercase_codes_are_countries() -> None:
    from scrapers.sources.dynamitejobs import _places

    assert _places(["ca", "US"])[0].countries == frozenset({"CA", "US"})
