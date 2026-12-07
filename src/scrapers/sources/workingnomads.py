"""Working Nomads' public job list (architecture/sites/workingnomads.md).

One call returns the newest ~40 jobs. Each job's `url` is a link-out that
redirects to the company's own page, which becomes `job_url`.
"""

from __future__ import annotations

import re
from typing import Any

from scrapers.core.ids import make_id, url_id
from scrapers.core.job import Job
from scrapers.core.location import Place, classify
from scrapers.http import Http
from scrapers.sources.base import FetchResult, text, utc_date

URL = "https://www.workingnomads.com/api/exposed_jobs/"
DEFAULT_CATEGORY = "Development"
_ID = re.compile(r"/job/go/(\d+)")


class WorkingNomads:
    name = "workingnomads"
    option_keys = frozenset({"category"})
    used_fields = frozenset(
        {"url", "title", "company_name", "category_name", "location", "pub_date", "description"}
    )
    known_fields = frozenset({"tags"})

    def fetch(self, http: Http, options: dict[str, Any]) -> FetchResult:
        category = str(options.get("category", DEFAULT_CATEGORY))
        data = http.get_json(URL)
        if not isinstance(data, list):
            raise ValueError("unexpected response: not a list")
        result = FetchResult()
        for item in data:
            if not isinstance(item, dict):
                continue
            result.saw(item, "pub_date")
            # Only this category is followed to the company page (one request each).
            if text(item.get("category_name")) != category:
                continue
            job = parse(item)
            if job:
                target = http.redirect_target(job.job_url)
                if target:
                    job.apply_links = [target, job.job_url]
                    job.job_url = target
                result.jobs.append(job)
        return result


def parse(item: dict[str, Any]) -> Job | None:
    url = text(item.get("url"))
    title = text(item.get("title"))
    if not url or not title:
        return None
    m = _ID.search(url)
    location = text(item.get("location")) or "Remote"
    found = classify(location)
    place = Place("remote", found.countries, found.worldwide)  # the site lists remote jobs only
    return Job(
        site="workingnomads",
        job_id=make_id("wn", m.group(1)) if m else url_id("wn", url),
        title=title,
        job_url=url,
        apply_links=[url],
        company=text(item.get("company_name")),
        location=location,
        places=[place],
        work_mode="remote",
        posted_at=utc_date(item.get("pub_date")),
        description_html=text(item.get("description")),
    )
