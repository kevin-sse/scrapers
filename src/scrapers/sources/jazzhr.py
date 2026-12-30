"""JazzHR company job boards, `<company>.applytojob.com` (architecture/sites/jazzhr.md).

The board page lists every job but no dates, so the job page's JobPosting data
is read for each title that matches our search phrases.
"""

from __future__ import annotations

import html
import re
from datetime import date
from typing import Any

from scrapers.core.criteria import norm_text
from scrapers.core.ids import make_id
from scrapers.core.job import Job
from scrapers.core.location import Place, classify, country_code
from scrapers.http import Http, HttpError
from scrapers.sources.base import FetchResult, board_list, obj, text
from scrapers.sources.greenhouse import fetch_boards
from scrapers.sources.remotefirstjobs import job_posting, organization_site

BOARD = "https://{board}.applytojob.com/apply"
MAX_PAGES = 60  # job pages read per run, over all boards
_JOB = re.compile(
    r"list-group-item-heading'>\s*<a href=\"(?P<url>https://[^\"]+/apply/(?P<id>[A-Za-z0-9]+)/[^\"]*)\">"
    r"(?P<title>.*?)</a>(?P<rest>.*?)</ul>",
    re.S,
)
# An unknown company name leads to JazzHR's own site; every board links there in its footer.
_UNKNOWN = 'rel="canonical" href="https://www.jazzhr.com'
_PLACE = re.compile(r"fa-map-marker'></i>(.*?)</li>", re.S)
_NAME = re.compile(r"<title>(.*?) - Career Page</title>", re.S)


class JazzHR:
    name = "jazzhr"
    option_keys = frozenset({"boards", "max_boards", "queries", "max_pages"})
    used_fields = frozenset({"title", "datePosted", "description", "hiringOrganization"})
    known_fields = frozenset(
        {"@context", "@type", "url", "validThrough", "employmentType", "jobLocation"}
        | {"experienceRequirements", "uniqueJobCode", "baseSalary", "jobLocationType"}
        | {"applicantLocationRequirements"}
    )

    def fetch(self, http: Http, options: dict[str, Any]) -> FetchResult:
        phrases = [norm_text(str(q)) for q in options.get("queries") or [] if str(q).strip()]
        left = int(options.get("max_pages", MAX_PAGES))
        skipped = 0

        def read(http: Http, board: str, company: str, result: FetchResult) -> None:
            nonlocal left, skipped
            page = http.get_text(BOARD.format(board=board.lower()))
            if _UNKNOWN in page:
                raise HttpError(BOARD.format(board=board), 404)
            m = _NAME.search(page)
            if m is None:  # one odd board is noted; it must not stop the others
                raise HttpError(BOARD.format(board=board), 200, "not a career page")
            jobs = listed(page, html.unescape(m.group(1)).strip() or company or board)
            # Remote jobs first, so office jobs are the ones that miss out at the cap.
            for job in sorted(jobs, key=lambda j: j.work_mode != "remote"):
                if any(p in norm_text(job.title) for p in phrases):
                    # Without its date an old job would look new, so it waits instead.
                    if left <= 0:
                        skipped += 1
                        continue
                    left -= 1
                    try:
                        posting = job_posting(http.get_text(job.job_url))
                    except HttpError:
                        posting = {}
                    if not posting:
                        skipped += 1
                        continue
                    result.saw(posting, "datePosted")
                    add_details(job, posting)
                result.jobs.append(job)

        result = fetch_boards(self.name, http, board_list(options), read)
        if skipped:
            result.notes.append(f"job pages not read {skipped}")
        return result


def listed(page: str, company: str) -> list[Job]:
    jobs = []
    for m in _JOB.finditer(page):
        found = _PLACE.search(m["rest"])
        location = _plain(found.group(1)) if found else ""
        place = classify(location)
        # Remote jobs say "Remote" as their place, so a bare city is an office job.
        mode = place.work_mode or ("onsite" if location else None)
        jobs.append(
            Job(
                site="jazzhr",
                job_id=make_id("jz", m["id"].lower()),  # links differ only by case
                title=_plain(m["title"]),
                job_url=html.unescape(m["url"]),
                apply_links=[html.unescape(m["url"])],
                company=company,
                location=location,
                places=[Place(mode, place.countries, place.worldwide)],
                work_mode=mode,
            )
        )
    return jobs


def add_details(job: Job, posting: dict[str, Any]) -> None:
    if posting.get("jobLocationType") == "TELECOMMUTE":
        job.work_mode = "remote"
    try:
        job.posted_at = date.fromisoformat(text(posting.get("datePosted"))[:10])
    except ValueError:
        job.posted_at = None
    address = obj(obj(posting.get("jobLocation")).get("address"))
    city = ", ".join(x for k in ("addressLocality", "addressRegion") if (x := text(address.get(k))))
    needs = country_code(text(obj(posting.get("applicantLocationRequirements")).get("name")))
    countries = frozenset({needs}) if needs else classify(city).countries
    known = job.places[0]
    job.places = [Place(job.work_mode, countries or known.countries, known.worldwide)]
    if city and city not in job.location:
        job.location = f"{job.location} ({city})" if job.location else city
    job.company_url = organization_site(posting)
    job.salary = _salary(obj(posting.get("baseSalary")))
    job.description_html = text(posting.get("description"))


def _salary(base: dict[str, Any]) -> str:
    value = obj(base.get("value"))
    low, high = (
        v if isinstance(v, int | float) else 0
        for v in (value.get("minValue"), value.get("maxValue"))
    )
    if not low and not high:
        return ""
    span = f"{low:,.0f}–{high:,.0f}" if low and high and low != high else f"{high or low:,.0f}"
    return " ".join(
        x for x in (span, text(base.get("currency")), text(value.get("unitText")).lower()) if x
    )


def _plain(fragment: str) -> str:
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", fragment)).split())
