"""VentureFizz's job board through WordPress' public REST API (architecture/sites/venturefizz.md).

One request returns the newest remote listings in the software and IT
categories. Owner-approved under D42: public data only, at most twice a day
(the site asks for 10 s between requests), and a block stops the site (D36).
"""

from __future__ import annotations

import html
from typing import Any

from scrapers.core.ids import make_id
from scrapers.core.job import Job
from scrapers.core.location import Place
from scrapers.http import Http
from scrapers.sources.base import FetchResult, obj, text, utc_date

URL = "https://venturefizz.com/wp-json/wp/v2/job_listing"
REMOTE_TYPE = "86"
# Software Engineering & QA, and IT, Security & DevOps.
CATEGORIES = "52,67"
PER_PAGE = "100"


class VentureFizz:
    name = "venturefizz"
    option_keys = frozenset({"categories"})
    used_fields = frozenset({"id", "date_gmt", "link", "title", "content", "metas"})
    known_fields = frozenset(
        {"_links", "aioseo_breadcrumb", "aioseo_breadcrumb_json", "aioseo_head"}
        | {"aioseo_head_json", "aioseo_meta_data", "aioseo_notices", "author", "class_list"}
        | {"comment_status", "date", "featured_media", "guid", "job_listing_category"}
        | {"job_listing_location", "job_listing_tag", "job_listing_type", "meta", "modified"}
        | {"modified_gmt", "permalink_manager", "ping_status", "slug", "status", "template"}
        | {"type"}
    )

    def fetch(self, http: Http, options: dict[str, Any]) -> FetchResult:
        params = {
            "per_page": PER_PAGE,
            "job_listing_type": REMOTE_TYPE,
            "job_listing_category": _categories(options.get("categories", CATEGORIES)),
        }
        data = http.get_json(URL, params)
        if not isinstance(data, list):
            raise ValueError("API changed: job_listing did not return a list")
        result = FetchResult()
        for item in data:
            if not isinstance(item, dict):
                continue
            result.saw(item, "date_gmt")
            if job := parse(item):
                result.jobs.append(job)
        return result


def parse(item: dict[str, Any]) -> Job | None:
    metas = obj(item.get("metas"))
    source_id = str(item.get("id") or "")
    title = html.unescape(text(obj(item.get("title")).get("rendered")))
    if not source_id or not title or metas.get("_job_filled") not in (None, "", 0, "0", False):
        return None
    remote = REMOTE_TYPE in obj(metas.get("_job_type"))
    mode = "remote" if remote else None
    apply_url = text(metas.get("_job_apply_url"))
    return Job(
        site="venturefizz",
        job_id=make_id("vf", source_id),
        title=title,
        job_url=text(item.get("link")),
        apply_links=[apply_url] if apply_url else [],
        company=html.unescape(text(metas.get("_job_employer_name"))),
        location=html.unescape(text(metas.get("_job_address"))),
        places=[Place(mode, frozenset({"US"}))],  # a US (Boston) board with no country field
        work_mode=mode,
        posted_at=utc_date(item.get("date_gmt")),  # WordPress' date_gmt is UTC with no zone
        description_html=text(obj(item.get("content")).get("rendered")),
    )


def _categories(value: object) -> str:
    """Category ids as the API wants them: "52,67"."""
    if isinstance(value, list):
        return ",".join(str(v).strip() for v in value)
    if isinstance(value, str | int):
        return str(value)
    raise ValueError("source.categories must be a category id list or text like 52,67")
