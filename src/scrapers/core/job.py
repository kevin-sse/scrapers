"""The Job record every source produces, and its sheet row (scraper-contract.md)."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime

from scrapers.core import cells
from scrapers.core.clock import stamp
from scrapers.core.desc_sig import desc_sig
from scrapers.core.location import Place
from scrapers.core.urls import ats_ref, clean, company_site, normalize

CONTRACT_HEADER = [
    "job_id",
    "scraped_at",
    "job_site",
    "title",
    "job_url",
    "apply_links",
    "company",
    "company_url",
    "location",
    "work_mode",
    "posted_at",
    "salary",
    "flags",
    "desc_sig",
]


@dataclass
class Job:
    site: str
    job_id: str
    title: str
    job_url: str
    company: str
    apply_links: list[str] = field(default_factory=list)
    company_url: str = ""
    location: str = ""
    places: list[Place] = field(default_factory=list)
    work_mode: str | None = None
    posted_at: date | None = None
    salary: str = ""
    description_html: str = ""
    # Flags the site states in its own fields (e.g. a clearance field); text matches add more.
    flags: list[str] = field(default_factory=list)


def ordered_links(links: list[str]) -> list[str]:
    """Cleaned, de-duplicated links with ATS postings first (order otherwise kept)."""
    seen: set[str] = set()
    out: list[str] = []
    for link in links:
        cleaned = clean(link)
        key = normalize(link) if cleaned else None
        if cleaned is None or key is None or key in seen:
            continue
        seen.add(key)
        out.append(cleaned)
    return sorted(out, key=lambda u: 0 if ats_ref(u) else 1)


def row_cells(job: Job, scraped_at: datetime, flags: list[str]) -> dict[str, str]:
    """Cell values for a USER_ENTERED append, keyed by contract header name."""
    job_url = clean(job.job_url) or ""
    company_url = company_site(job.company_url)  # never a job board's page about the company
    return {
        "job_id": cells.text(job.job_id),
        "scraped_at": cells.text(stamp(scraped_at)),
        "job_site": cells.text(job.site),
        "title": cells.hyperlink(job_url, job.title),
        "job_url": cells.text(job_url),
        "apply_links": cells.text("\n".join(ordered_links(job.apply_links or [job_url]))),
        "company": cells.hyperlink(company_url, job.company),
        "company_url": cells.text(company_url),
        "location": cells.text(job.location),
        "work_mode": cells.text(job.work_mode or ""),
        "posted_at": cells.text(job.posted_at.isoformat() if job.posted_at else ""),
        "salary": cells.text(job.salary),
        "flags": cells.text(", ".join(flags)),
        "desc_sig": cells.text(desc_sig(job.description_html)),
    }
