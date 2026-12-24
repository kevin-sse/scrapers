"""find-sites: what counts as a new job site. Protects against listing known sites and tools."""

from __future__ import annotations

import httpx

from scrapers.core.sheets import TabInfo
from scrapers.find_sites import (
    SITES_FILE,
    Found,
    from_jobs,
    from_launches,
    known_hosts,
    probe,
    unknown,
)


def client(pages: dict[str, httpx.Response]) -> httpx.Client:
    def answer(request: httpx.Request) -> httpx.Response:
        return pages.get(f"{request.url.host}{request.url.path}", httpx.Response(404))

    return httpx.Client(transport=httpx.MockTransport(answer))


def test_launches_keep_job_sites_and_drop_tools() -> None:
    hits = [
        {
            "url": "https://a.example/",
            "title": "Show HN: A remote job board",
            "created_at": "2026-12-01T",
        },
        {
            "url": "https://b.example/",
            "title": "Show HN: Resume builder for jobs",
            "created_at": "2026-12-02T",
        },
        {"url": "https://c.example/", "title": "Show HN: A jobs site", "created_at": "2026-12-03T"},
        {"url": None, "title": "Show HN: Jobs", "created_at": "2026-12-04T"},
    ]
    api = client({"hn.algolia.com/api/v1/search_by_date": httpx.Response(200, json={"hits": hits})})
    assert [f.host for f in from_launches(api, 30)] == ["c.example", "a.example"]


def test_known_and_shared_hosts_are_not_new() -> None:
    known = known_hosts("| startup.jobs | and https://www.dice.com/about |")
    found = [
        Found(h, f"https://{h}/", "")
        for h in ("startup.jobs", "jobs.dice.com", "me.github.io", "new.example", "new.example")
    ]
    assert [f.host for f in unknown(found, known)] == ["new.example"]


def test_the_list_names_the_sites_we_already_judged() -> None:
    known = known_hosts(SITES_FILE.read_text(encoding="utf-8"))
    assert {"linkedin.com", "startup.jobs", "euremotejobs.com", "jobs.accel.com"} <= known


class Sheet:
    def tabs(self, _id: str) -> list[TabInfo]:
        return [TabInfo("2026-12-23", 1, 1, 1)]

    def get(self, _id: str, _ranges: list[str]) -> list[list[list[str]]]:
        rows = [[name, f"https://{name}.hire.example/1"] for name in ("ann", "bob", "cy")]
        return [[["company", "job_url"], *rows, ["ann", "https://ann.example/2"]]]


def test_a_host_used_by_several_companies_is_listed_and_a_company_page_is_not() -> None:
    assert [f.host for f in from_jobs(Sheet(), "S")] == ["hire.example"]  # type: ignore[arg-type]


def test_first_look_asks_robots_and_sees_checks() -> None:
    page = httpx.Response(200, text="Remote jobs in the United States __NEXT_DATA__")
    site = Found("a.example", "https://a.example/jobs", "")
    no = httpx.Response(200, text="User-agent: *\nDisallow: /jobs")
    pages = {"a.example/jobs": page}
    assert probe(client(pages), site) == "readable, mentions US or $, page data"
    assert probe(client({**pages, "a.example/robots.txt": no}), site) == "robots.txt says no"
    check = httpx.Response(403, text="<title>Just a moment...</title>")
    assert probe(client({"a.example/jobs": check}), site) == "bot check"
