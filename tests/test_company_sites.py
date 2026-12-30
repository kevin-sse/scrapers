"""Where `company_url` comes from: the company's own website or nothing."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

import pytest
from helpers import StubHttp, fixture_text

from scrapers.core.job import Job, row_cells
from scrapers.core.urls import company_site
from scrapers.http import HttpError
from scrapers.run import MAX_SITE_LOOKUPS, add_company_sites
from scrapers.sources import dynamitejobs, greenhouse, greylock, jobright, topstartups
from scrapers.sources.ashby import Ashby
from scrapers.sources.builtin import BuiltIn
from scrapers.sources.jazzhr import JazzHR
from scrapers.sources.remotefirstjobs import organization_site
from scrapers.sources.simplify import Simplify


def job(n: int = 1, company: str = "Acme", **kw: Any) -> Job:
    url = f"https://simplify.jobs/p/{n}"
    return Job(
        **{"site": "a", "job_id": f"a-{n}", "title": "x", "job_url": url} | kw, company=company
    )


@pytest.mark.parametrize(
    ("url", "site"),
    [
        ("http://www.samsara.com?utm_source=topstartups.io", "http://www.samsara.com"),
        ("https://acme.com/about", "https://acme.com/about"),
        ("https://builtin.com/company/acme", ""),
        ("https://www.remoterocketship.com/company/acme/", ""),
        ("https://acme.applytojob.com/apply", ""),
        ("https://www.linkedin.com/company/acme/", ""),
        ("https://netflix.com", "https://netflix.com"),  # ends like x.com, but isn't it
        ("acme.com", ""),
        ("https://acme", ""),
        ("", ""),
    ],
)
def test_only_a_companys_own_website_counts(url: str, site: str) -> None:
    assert company_site(url) == site


def test_a_board_page_is_never_written_as_the_company_website() -> None:
    now = datetime(2026, 12, 29, tzinfo=UTC)
    cells = row_cells(job(company_url="https://builtin.com/company/acme"), now, [])
    assert (cells["company"], cells["company_url"]) == ("'Acme", "")
    cells = row_cells(job(company_url="https://acme.com/"), now, [])
    assert cells["company"] == '=HYPERLINK("https://acme.com/", "Acme")'


def test_lists_that_carry_the_website() -> None:
    item = {"jobId": "1", "jobTitle": "Engineer"}
    found = jobright.parse(item, {"companyName": "A", "companyURL": "https://a.example"})
    assert found and found.company_url == "https://a.example"

    items = dynamitejobs.jobs(fixture_text("dynamitejobs.html"))
    assert dynamitejobs.parse(items[0]).company_url == "https://redditinc.com"  # type: ignore[union-attr]

    jobs = greylock.Greylock().fetch(StubHttp([fixture_text("greylock.html")]), {}).jobs
    assert all(j.company_url.startswith("https://") for j in jobs)

    cards = topstartups.cards(fixture_text("topstartups.html"))
    assert company_site(cards[0]["company_url"]) == "http://www.wrapbook.com/"
    assert all("ashbyhq" not in c.get("company_url", "") for c in cards)  # not the job's link


def test_builtin_leaves_it_blank() -> None:
    jobs = BuiltIn().fetch(StubHttp([fixture_text("builtin.html")] * 9), {"max_pages": 1}).jobs
    assert jobs and all(j.company and not j.company_url for j in jobs)


def test_greenhouse_uses_only_a_www_address_of_the_company() -> None:
    def url_for(link: str) -> str:
        found = greenhouse.parse({"id": 1, "title": "x", "absolute_url": link}, "acme", "Acme")
        return found.company_url if found else "?"

    assert url_for("https://www.acme.com/job-posting?gh_jid=1") == "https://www.acme.com/"
    assert url_for("https://job-boards.greenhouse.io/acme/jobs/1") == ""
    assert url_for("https://careers.acme.com/jobs/1?gh_jid=1") == ""


def test_job_posting_data_names_the_website() -> None:
    links = ["https://www.linkedin.com/company/sonicwall/", "http://www.sonicwall.com/"]
    assert organization_site({"hiringOrganization": {"sameAs": links}}) == links[1]
    own_page = "https://remotefirstjobs.com/companies/openai"
    assert organization_site({"hiringOrganization": {"sameAs": own_page}}) == ""
    assert organization_site({}) == ""


def test_jazzhr_takes_it_from_the_job_page() -> None:
    http = StubHttp([fixture_text("jazzhr.html"), *[fixture_text("jazzhr_job.html")] * 9])
    options = {"boards": ["x"], "queries": ["engineer"], "max_pages": 1}
    jobs = JazzHR().fetch(http, options).jobs
    assert "http://www.Bvteck.com" in {j.company_url for j in jobs}


def test_ashby_asks_the_board_page() -> None:
    url = "https://jobs.ashbyhq.com/ramp/34413f8d-26ff-4bff-a5b5-6ec1d7bd9e1f"
    http = StubHttp(['{"name":"Ramp","publicWebsite":"https://ramp.com","customJobsPageUrl":null}'])
    assert Ashby().company_site(http, job(job_url=url)) == "https://ramp.com"
    assert http.requests[0][0] == "https://jobs.ashbyhq.com/ramp"
    assert Ashby().company_site(StubHttp(['{"publicWebsite":null}']), job(job_url=url)) == ""


def page(site: str) -> str:
    return (
        '<script type="application/ld+json">{"@type": "JobPosting", "hiringOrganization": '
        f'{{"@type": "Organization", "name": "Aledade", "sameAs": "{site}"}}}}</script>'
    )


def test_lookup_asks_once_per_company_and_only_when_missing() -> None:
    jobs = [job(1), job(2, "ACME, Inc."), job(3, "B", company_url="https://b.example/")]
    http = StubHttp([page("https://www.acme.com/")])
    add_company_sites(Simplify(), http, jobs)
    assert len(http.requests) == 1
    assert [j.company_url for j in jobs] == ["https://www.acme.com/"] * 2 + ["https://b.example/"]


def test_lookup_is_bounded_per_run() -> None:
    jobs = [job(n, f"Company {n}") for n in range(MAX_SITE_LOOKUPS + 5)]
    http = StubHttp([page("https://acme.com/")] * len(jobs))
    add_company_sites(Simplify(), http, jobs)
    assert len(http.requests) == MAX_SITE_LOOKUPS


def test_lookup_skips_a_gone_page_but_stops_when_refused() -> None:
    jobs = [job(n, f"Company {n}") for n in range(4)]
    http = StubHttp(
        [HttpError("https://a", 404), page("https://b.example/"), HttpError("https://a", 403)]
    )
    add_company_sites(Simplify(), http, jobs)
    assert len(http.requests) == 3
    assert [j.company_url for j in jobs] == ["", "https://b.example/", "", ""]
