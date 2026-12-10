"""Jobright's public US-remote software jobs page (architecture/sites/jobright.md).

`/remote-jobs` embeds its 20 newest jobs as page data, about 3 hours' worth,
so the row runs hourly. Owner-approved under D41: public page only, and a
block or bot check stops the site (D36).
"""

from __future__ import annotations

import json
import re
from typing import Any

from scrapers.core.ids import make_id
from scrapers.core.job import Job
from scrapers.http import Http
from scrapers.sources.base import FetchResult, obj, places_from_names, text, utc_date

URL = "https://jobright.ai/remote-jobs"
JOB_PAGE = "https://jobright.ai/jobs/info/{id}"
_NEXT_DATA = re.compile(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', re.S)
_MODES = {"remote": "remote", "hybrid": "hybrid", "onsite": "onsite", "on-site": "onsite"}


class Jobright:
    name = "jobright"
    option_keys = frozenset({"url"})
    used_fields = frozenset(
        {"jobId", "jobTitle", "jobLocation", "jobLocations", "workModel", "publishTime"}
        | {"salaryDesc", "jobSummary"}
    )
    known_fields = frozenset(
        {"applicantsCount", "applyLink", "coreResponsibilities", "employmentType", "h1BStatus"}
        | {"isRemote", "jdLogo", "jobLocationDescription", "jobLocationWorkModels"}
        | {"jobNlpTitle", "jobSeniority", "jobTags", "jobtargetEasyapply", "lat", "lng"}
        | {"minYearsOfExperience", "publishTimeDesc", "recommendationTags", "requirements", "url"}
        | {"oteAvailable", "oteSalaryDesc"}
    )

    def fetch(self, http: Http, options: dict[str, Any]) -> FetchResult:
        result = FetchResult()
        for entry in entries(http.get_text(str(options.get("url", URL)))):
            item = obj(entry.get("jobResult"))
            result.saw(item, "publishTime")
            if job := parse(item, obj(entry.get("companyResult"))):
                result.jobs.append(job)
        return result


def entries(page_html: str) -> list[dict[str, Any]]:
    """The page's job entries; ValueError when the page no longer carries them."""
    m = _NEXT_DATA.search(page_html)
    if not m:
        raise ValueError("page changed: no __NEXT_DATA__ script")
    try:
        data = json.loads(m.group(1))["props"]["pageProps"]["defaultData"]
    except (KeyError, TypeError, json.JSONDecodeError) as e:
        raise ValueError(f"page changed: no defaultData ({e})") from e
    if not isinstance(data, list):
        raise ValueError("page changed: defaultData is not a list")
    return [e for e in data if isinstance(e, dict)]


def parse(item: dict[str, Any], company: dict[str, Any]) -> Job | None:
    source_id = text(item.get("jobId"))
    title = text(item.get("jobTitle"))
    if not source_id or not title:
        return None
    mode = _MODES.get(text(item.get("workModel")).lower())
    names = [text(n) for n in item.get("jobLocations") or [] if text(n)]
    location = text(item.get("jobLocation")) or ", ".join(names)
    salary = text(item.get("salaryDesc"))
    url = JOB_PAGE.format(id=source_id)  # the company's own link needs a login
    return Job(
        site="jobright",
        job_id=make_id("jr", source_id),
        title=title,
        job_url=url,
        apply_links=[url],
        company=text(company.get("companyName")),
        location=location,
        places=places_from_names(names or [location], mode),
        work_mode=mode,
        posted_at=utc_date(item.get("publishTime")),  # UTC: "4 minutes ago" matched UTC
        salary="" if salary.lower() == "none" else salary,
        description_html=text(item.get("jobSummary")),
    )
