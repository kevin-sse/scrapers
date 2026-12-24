"""Finds job sites we don't know yet: launches posted on Hacker News, and hosts in our own jobs.

Prints a table to read; it changes nothing. A site you decide on goes into architecture/sites.md,
which also stops it from being listed again.
"""

from __future__ import annotations

import re
import time
from collections import defaultdict
from collections.abc import Iterable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlencode, urlsplit
from urllib.robotparser import RobotFileParser

import httpx

from scrapers.core.sheets import SheetsClient
from scrapers.core.table import DATE_TAB

SITES_FILE = Path(__file__).parents[2] / "architecture" / "sites.md"
HN_SEARCH = "https://hn.algolia.com/api/v1/search_by_date"
QUERIES = ("job board", "remote jobs", "job search", "startup jobs", "jobs aggregator", "jobs")
USER_AGENT = "scrapers/0.1 (job feed reader)"
WORKERS = 10
MIN_COMPANIES = 3  # a host used by fewer companies is one company's own page
# Places that host other people's projects, so the host says nothing about the site.
SHARED_HOSTS = ("github.com", "github.io", "chromewebstore.google.com", "apify.com", "airtable.com")

_JOBS = re.compile(r"\bjobs?\b|\bhiring\b|\broles\b", re.I)
_NOT_A_BOARD = re.compile(
    r"\b(resume|cv|cover letter|tracker|interview|extension|queue|cron|cli|self.?hosted)\b", re.I
)
_CHECK = re.compile(r"just a moment|_cf_chl|captcha-delivery|security checkpoint", re.I)
_LINK = re.compile(r"""https?://[^\s"',|)\]]+""")
_US = re.compile(r"\b(United States|USA|US)\b|\$\d{2,3},?\d{0,3}k?\b")


@dataclass(frozen=True)
class Found:
    host: str
    url: str
    why: str


def host_of(url: str) -> str:
    return (urlsplit(url).hostname or "").removeprefix("www.")


def known_hosts(text: str) -> set[str]:
    """Hosts named anywhere in sites.md."""
    return set(re.findall(r"\b(?:[a-z0-9-]+\.)+[a-z]{2,}\b", text.lower().replace("www.", "")))


def is_known(host: str, known: set[str]) -> bool:
    parts = host.split(".")
    return any(".".join(parts[i:]) in known for i in range(len(parts) - 1))


def from_launches(client: httpx.Client, days: int) -> list[Found]:
    """ "Show HN" posts about job sites, newest first."""
    since = int(time.time()) - days * 86_400
    found: dict[str, tuple[str, Found]] = {}
    for query in QUERIES:
        params = {
            "query": query,
            "tags": "show_hn",
            "numericFilters": f"created_at_i>{since}",
            "hitsPerPage": 200,
        }
        r = client.get(f"{HN_SEARCH}?{urlencode(params)}")
        r.raise_for_status()
        for hit in r.json()["hits"]:
            url, title = hit.get("url") or "", hit.get("title") or ""
            if not url or not _JOBS.search(title) or _NOT_A_BOARD.search(title):
                continue
            posted = hit["created_at"][:10]
            name = title.removeprefix("Show HN: ").replace("|", "/")
            found[host_of(url)] = (posted, Found(host_of(url), url, f"launched {posted}: {name}"))
    return [f for _, f in sorted(found.values(), key=lambda x: x[0], reverse=True)]


def from_jobs(client: SheetsClient, sheet_id: str) -> list[Found]:
    """Hosts that several companies in the Jobs sheet post on."""
    tabs = [t.title for t in client.tabs(sheet_id) if DATE_TAB.match(t.title)]
    companies: dict[str, set[str]] = defaultdict(set)
    for grid in client.get(sheet_id, [f"'{t}'" for t in tabs]) if tabs else []:
        header = [str(h).strip().lower() for h in grid[0]] if grid else []
        if "company" not in header:
            continue
        at = header.index("company")
        for row in grid[1:]:
            company = str(row[at]).strip().lower() if at < len(row) else ""
            for url in _LINK.findall(" ".join(map(str, row))):
                # Companies get their own subdomain on many platforms; the site is what follows it.
                companies[".".join(host_of(url).split(".")[-2:])].add(company)
    ranked = sorted(companies.items(), key=lambda x: -len(x[1]))
    return [
        Found(host, f"https://{host}/", f"{len(names)} companies in Jobs link to it")
        for host, names in ranked
        if host and len(names) >= MIN_COMPANIES
    ]


def unknown(found: Iterable[Found], known: set[str]) -> list[Found]:
    seen: set[str] = set()
    out = []
    for f in found:
        shared = any(f.host == h or f.host.endswith(f".{h}") for h in SHARED_HOSTS)
        if shared or f.host in seen or is_known(f.host, known):
            continue
        seen.add(f.host)
        out.append(f)
    return out


def probe(client: httpx.Client, f: Found) -> str:
    """What one plain request to the page shows, after asking robots.txt."""
    base = "{0.scheme}://{0.netloc}".format(urlsplit(f.url))
    try:
        robots = client.get(f"{base}/robots.txt")
        if robots.status_code == 200 and "<html" not in robots.text[:500].lower():
            rules = RobotFileParser()
            rules.parse(robots.text.splitlines())
            if not rules.can_fetch(USER_AGENT, f.url):
                return "robots.txt says no"
        r = client.get(f.url)
    except httpx.HTTPError as e:
        return f"no answer ({type(e).__name__})"
    if _CHECK.search(r.text[:60_000]):
        return "bot check"
    if r.status_code != 200:
        return f"HTTP {r.status_code}"
    data = [
        name
        for name, mark in (
            ("page data", "__NEXT_DATA__"),
            ("JobPosting", '"JobPosting"'),
            ("RSS", "application/rss+xml"),
        )
        if mark in r.text
    ]
    us = "mentions US or $" if _US.search(r.text) else "no US mention"
    return ", ".join(["readable", us, *data])


def table(rows: Iterable[tuple[Found, str]]) -> str:
    lines = ["| Site | Why listed | First look |", "|---|---|---|"]
    lines += [f"| <{f.url}> | {f.why} | {look} |" for f, look in rows]
    return "\n".join(lines)


def find_sites(client: SheetsClient, jobs_sheet_id: str, days: int) -> str:
    known = known_hosts(SITES_FILE.read_text(encoding="utf-8"))
    headers = {"User-Agent": USER_AGENT}
    with httpx.Client(timeout=10, follow_redirects=True, headers=headers) as http:
        launched = unknown(from_launches(http, days), known)
        used = unknown(from_jobs(client, jobs_sheet_id), known)
        # Every host is a different site, so no site gets more than its own two requests.
        with ThreadPoolExecutor(WORKERS) as pool:
            looked = list(zip(launched, pool.map(lambda f: probe(http, f), launched), strict=True))
    return "\n".join(
        [
            f"## Launched in the last {days} days ({len(launched)})",
            table(looked),
            "",
            f"## In our own jobs, not in sites.md ({len(used)})",
            table((f, "") for f in used),
        ]
    )
