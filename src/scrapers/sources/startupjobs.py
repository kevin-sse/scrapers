"""startup.jobs through its public MCP server (architecture/sites/startupjobs.md)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

from scrapers.core.ids import make_id
from scrapers.core.job import Job
from scrapers.core.location import Place
from scrapers.http import Http
from scrapers.sources.base import FetchResult, obj, text, utc_date

URL = "https://api.startup.jobs/mcp"
PAGE_SIZE = 50
MAX_PAGES = 4  # per search
DAYS = 7
_MODES = {"remote": "remote", "hybrid": "hybrid", "on-site": "onsite"}


class StartupJobs:
    name = "startupjobs"
    option_keys = frozenset({"queries", "country", "workplace_type", "days", "max_pages"})
    used_fields = frozenset(
        {"id", "title", "url", "published_at", "workplace_type", "location", "salary", "company"}
    )
    known_fields = frozenset({"employment_type", "roles"})

    def fetch(self, http: Http, options: dict[str, Any]) -> FetchResult:
        """One search per title: the site takes a single phrase at a time."""
        result = FetchResult(complete=True)
        since = datetime.now(UTC) - timedelta(days=float(options.get("days", DAYS)))
        filters = {
            "country": options.get("country", "US"),
            "workplace_type": options.get("workplace_type", "remote"),
            "posted_after": since.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "limit": PAGE_SIZE,
        }
        seen: set[str] = set()
        for query in options.get("queries") or []:
            cursor = ""
            titles: list[str] = []
            for _ in range(int(options.get("max_pages", MAX_PAGES))):
                page = search(
                    http, {"q": query, **filters, **({"cursor": cursor} if cursor else {})}
                )
                for item in page["jobs"]:
                    if not isinstance(item, dict):
                        continue
                    result.saw(item, "published_at")
                    job = parse(item)
                    if job:
                        titles.append(job.title)
                    if job and job.job_id not in seen:
                        seen.add(job.job_id)
                        result.jobs.append(job)
                cursor = text(page.get("next_cursor"))
                if not cursor:
                    break
            else:
                result.complete = False
                result.notes.append(f"cap hit: {query}")
            result.searched[query] = titles
        return result


def search(http: Http, arguments: dict[str, Any]) -> dict[str, Any]:
    params = {"name": "search_jobs", "arguments": arguments}
    body = {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": params}
    reply = obj(http.post_json(URL, body))
    # A refused call still answers HTTP 200, with the reason inside.
    answer = obj(reply.get("result"))
    page = obj(answer.get("structuredContent"))
    if answer.get("isError") or not isinstance(page.get("jobs"), list):
        raise ValueError(f"search refused: {reply.get('error') or answer.get('content')}")
    return page


def parse(item: dict[str, Any]) -> Job | None:
    title, url = text(item.get("title")), text(item.get("url"))
    if not item.get("id") or not title or not url:
        return None
    mode = _MODES.get(text(item.get("workplace_type")))
    where, company = obj(item.get("location")), obj(item.get("company"))
    code = text(where.get("country_code")).upper()
    return Job(
        site="startupjobs",
        job_id=make_id("suj", str(item["id"])),
        title=title,
        job_url=url,  # their terms: the title must link to their page
        apply_links=[url],
        company=text(company.get("name")),
        company_url=text(company.get("website_url")),
        location=", ".join(x for k in ("city", "state", "country") if (x := text(where.get(k)))),
        places=[Place(mode, frozenset({code} if code else ()))],
        work_mode=mode,
        posted_at=utc_date(item.get("published_at")),
        salary=text(item.get("salary")),
    )
