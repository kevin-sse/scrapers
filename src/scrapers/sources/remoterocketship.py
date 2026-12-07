"""Remote Rocketship's job list pages (architecture/sites/remoterocketship.md).

Each page embeds its 20 jobs as JSON (`__NEXT_DATA__` →
`props.pageProps.initialJobOpenings`), so plain HTTP is enough. Terms forbid
scraping; the owner keeps the site (D32): public pages only.
"""

from __future__ import annotations

import json
import re
from typing import Any
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from scrapers.core.ids import make_id
from scrapers.core.job import Job, ordered_links
from scrapers.core.location import Place, classify
from scrapers.core.urls import JOB_BOARD_HOSTS, clean, is_company_form
from scrapers.http import Http
from scrapers.sources.base import FetchResult, obj, text, utc_date

BASE = "https://www.remoterocketship.com"
DEFAULT_URL = (
    BASE + "/?page=1&sort=DateAdded&locations=United+States"
    "&jobTitle=Full-stack+Engineer%2CBackend+Engineer%2CFrontend+Engineer%2CSoftware+Engineer"
    "&seniority=mid%2Csenior&companySize=1%2C10-51%2C200-11%2C50-201%2C500"
)
DEFAULT_MAX_PAGES = 3
MODES = {"remote", "hybrid", "onsite"}
# Fields the page repeats per language, e.g. roleTitleBrazil.
_LOCALIZED = (
    "benefits", "jobDescriptionSummary", "roleDescription", "roleRequirements", "roleTitle",
    "slug", "twoLineJobDescriptionSummary",
)  # fmt: skip
_NEXT_DATA = re.compile(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', re.S)


class RemoteRocketship:
    name = "remoterocketship"
    option_keys = frozenset({"url", "max_pages"})
    used_fields = frozenset(
        {"id", "roleTitle", "slug", "url", "created_at", "company", "location", "locationType"}
        | {"salaryRange", "jobDescriptionSummary"}
    )
    known_fields = frozenset(
        {"categories", "dateDeleted", "descriptionLanguage", "employmentType", "ghostScore"}
        | {"ghostSignals", "isEntryLevel", "isJunior", "isLead", "isMidLevel", "isOnLinkedIn"}
        | {"isPromoted", "isSenior", "locationCity", "locationCountries", "locationUSStates"}
        | {"categorizedJobFunction", "categorizedJobTitle", "salaryEstimate", "scoringKeywords"}
        | {"techStack", "twoLineJobDescriptionSummary", "educationRequirementsCredentialCategory"}
        | {f"{base}{lang}" for base in _LOCALIZED for lang in ("Brazil", "France", "Germany")}
        | {"requiredLanguages", "seniority", "validUntilDate"}
    )

    def fetch(self, http: Http, options: dict[str, Any]) -> FetchResult:
        url = str(options.get("url", DEFAULT_URL))
        max_pages = int(options.get("max_pages", DEFAULT_MAX_PAGES))
        result = FetchResult()
        seen: set[str] = set()
        for page in range(1, max_pages + 1):
            items = jobs_from_html(http.get_text(page_url(url, page)))
            if not items:
                break
            for item in items:
                if not isinstance(item, dict):
                    continue
                result.saw(item, "created_at")
                job = parse(item)
                if job and job.job_id not in seen:
                    seen.add(job.job_id)
                    result.jobs.append(job)
            if page == max_pages:
                result.notes.append("cap hit")
        return result


def page_url(url: str, page: int) -> str:
    parts = urlsplit(url)
    query = [(k, v) for k, v in parse_qsl(parts.query) if k != "page"] + [("page", str(page))]
    return urlunsplit(parts._replace(query=urlencode(query)))


def jobs_from_html(page_html: str) -> list[Any]:
    """The page's job list; ValueError when the page no longer carries it."""
    m = _NEXT_DATA.search(page_html)
    if not m:
        raise ValueError("page changed: no __NEXT_DATA__ script")
    try:
        jobs = json.loads(m.group(1))["props"]["pageProps"]["initialJobOpenings"]
    except (KeyError, TypeError, json.JSONDecodeError) as e:
        raise ValueError(f"page changed: no initialJobOpenings ({e})") from e
    if not isinstance(jobs, list):
        raise ValueError("page changed: initialJobOpenings is not a list")
    return jobs


def salary_text(r: Any) -> str:
    if not isinstance(r, dict) or not (r.get("min") or r.get("max")):
        return ""

    def k(n: Any) -> str:
        if not isinstance(n, int | float) or not n:
            return ""
        return f"{n / 1000:g}k" if n >= 1000 else f"{n:g}"

    lo, hi = k(r.get("min")), k(r.get("max"))
    span = f"{lo}–{hi}" if lo and hi and lo != hi else (lo or hi)
    tail = " ".join(text(r.get(x)) for x in ("currencyCode", "salaryType") if r.get(x))
    return f"{span} {tail}".strip()


def parse(item: dict[str, Any]) -> Job | None:
    company = obj(item.get("company"))
    source_id = str(item.get("id") or "").strip()
    slug, company_slug = text(item.get("slug")), text(company.get("slug"))
    if not source_id or not slug or not company_slug:
        return None
    page = f"{BASE}/publicjobs/company/{company_slug}/jobs/{slug}/"
    links = ordered_links([text(item.get("url")), page])
    mode = text(item.get("locationType")).lower()
    location = text(item.get("location"))
    place = classify(location)
    return Job(
        site="remoterocketship",
        job_id=make_id("rr", source_id),
        title=text(item.get("roleTitle")),
        # The company's own posting when the site gives one; the site's page stays an apply link.
        job_url=links[0] if is_company_form(links[0], JOB_BOARD_HOSTS) else page,
        apply_links=links,
        company=text(company.get("name")),
        company_url=clean(text(company.get("homePageURL"))) or f"{BASE}/company/{company_slug}/",
        location=location,
        places=[
            Place(mode if mode in MODES else place.work_mode, place.countries, place.worldwide)
        ],
        work_mode=mode if mode in MODES else None,
        posted_at=utc_date(item.get("created_at")),
        salary=salary_text(item.get("salaryRange")),
        description_html=text(item.get("jobDescriptionSummary")),  # the page has only a summary
    )
