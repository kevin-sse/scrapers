"""Writes what the browser extension must agree with: `python tests/extension_cases.py`.

The extension repeats some rules in JavaScript. These files hold inputs with
this code's results; the extension's tests must reach the same results.
"""

from __future__ import annotations

import json
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

from scrapers.core.clock import stamp
from scrapers.core.criteria import CriteriaError, norm_company, resolve
from scrapers.core.job import row_cells
from scrapers.core.location import (
    OTHER_PLACES,
    REMOTE,
    STATE_CODES,
    US_NAMES,
    US_STATES,
    WORLDWIDE,
    classify,
)
from scrapers.core.urls import JOB_BOARD_HOSTS, NOT_COMPANY_HOSTS
from scrapers.run import keep
from scrapers.sources.remoterocketship import RemoteRocketship, jobs_from_html, parse

ROOT = Path(__file__).parent.parent
FIELDS = [
    "id",
    "roleTitle",
    "slug",
    "url",
    "created_at",
    "location",
    "locationType",
    "salaryRange",
    "jobDescriptionSummary",
]
TODAY = date(2026, 12, 8)
NOW = datetime(2026, 12, 8, 5, 4, 3, tzinfo=UTC)
DEFAULT = {
    "title_include": ["software engineer", "full stack", "c#", r"re:\bsr\.? dev\b"],
    "title_exclude": ["staff", "manager", "intern"],
    "companies_exclude": ["Acme Inc."],
    "flags": {
        "clearance": ["security clearance", "clearance", "ts sci"],
        "government": ["federal government", r"re:us citizens? only"],
    },
}


def items() -> list[dict[str, Any]]:
    page = (ROOT / "tests/fixtures/remoterocketship.html").read_text(encoding="utf-8")
    real = [
        {
            **{k: i.get(k) for k in FIELDS},
            "company": {k: i["company"].get(k) for k in ("name", "slug", "homePageURL")},
        }
        for i in jobs_from_html(page)
    ]
    usd = {"currencyCode": "USD"}
    acme = {"name": "ACME, LLC", "slug": "acme", "homePageURL": None}
    changes: list[dict[str, Any]] = [
        {"url": "https://www.linkedin.com/jobs/view/123?trk=x"},
        {"url": None},
        {"url": "https://acme.com/careers?gh_jid=55&utm_source=rr&q=a%20b*~(c)#top"},
        {"url": "https://boards.greenhouse.io/acme/jobs/77?gh_jid=77&gh_src=z"},
        {
            "created_at": "2026-12-07T06:30:00",
            "salaryRange": {"min": 45.5, "max": None, **usd, "salaryType": "per hour"},
        },
        {"salaryRange": None, "created_at": None, "locationType": "Flexible", "company": acme},
        {"salaryRange": {"min": 137500, "max": 137500, **usd, "salaryType": "per year"}},
        {"slug": ""},
        {"created_at": "2026-12-01T05:59:00+00:00"},
        {"created_at": "2026-12-01T06:01:00+00:00"},
        {"company": {**acme, "homePageURL": "https://www.linkedin.com/company/acme"}},
        {"company": {**acme, "homePageURL": "http://www.Acme.com?utm_source=rr"}},
        {"locationType": "hybrid"},
        {"location": "Canada"},
        {"location": "Worldwide"},
        {"roleTitle": "Staff Software Engineer"},
        {"roleTitle": "Data Scientist"},
        {"roleTitle": 'Software Engineer "Core"', "jobDescriptionSummary": ""},
        {"jobDescriptionSummary": "Two&nbsp;words"},
        {"jobDescriptionSummary": "<p>TS/SCI&nbsp;required</p>"},
        {"jobDescriptionSummary": "<li>No clearance needed</li><li>US citizen only</li>"},
    ]
    return real + [{**real[0], "id": n, **c} for n, c in enumerate(changes, start=1)]


def job_cases() -> dict[str, Any]:
    raw = items()
    criteria = {**DEFAULT, "drop_flags": ["clearance"]}
    rules = resolve(json.dumps(criteria), "")
    expected: list[dict[str, Any] | None] = []
    for item in raw:
        job = parse(item)
        if job is None:
            expected.append(None)
            continue
        ok, flags = keep(job, rules, TODAY)
        expected.append(
            {
                "job_id": job.job_id,
                "title": job.title,
                "job_url": job.job_url,
                "apply_links": job.apply_links,
                "company": job.company,
                "company_url": job.company_url,
                "location": job.location,
                "work_mode": job.work_mode,
                "posted_at": job.posted_at.isoformat() if job.posted_at else "",
                "salary": job.salary,
                "keep": ok,
                "flags": flags,
                "row": row_cells(job, NOW, flags),
            }
        )
    return {
        "items": raw,
        "criteria": criteria,
        "today": TODAY.isoformat(),
        "now": NOW.isoformat(),
        "expected": expected,
    }


def rule_cases() -> dict[str, Any]:
    default = json.dumps(DEFAULT)
    rules = resolve(default, "")
    titles = [
        "Senior Software Engineer",
        "FULL.STACK dev",
        "Full-Stack Developer",
        "C# Developer",
        "Sr. Dev",
        "Software Engineering",
        "Staff Software Engineer",
        "Software Engineer, International",
        "Data Scientist",
    ]
    texts = [
        "Active security clearance required.",
        "No security clearance required.",
        "Security clearance is not required for this role.",
        "This role doesn’t need a security clearance.",
        "Clearance not required; remote OK.",
        "Security clearance required. Not a contract role.",
        "<li>No visa sponsorship</li><li>Security clearance required</li>",
        "Must hold TS/SCI, no exceptions.",
        "Works with the federal government. US citizens only",
        "Nothing special",
    ]
    places = [
        "US Only",
        "Remote - USA",
        "Worldwide",
        "Anywhere in the world",
        "UK Only",
        "Americas, LATAM, Canada, USA timezones",
        "Austin, TX",
        "Hybrid - New York",
        "On-site: New Mexico",
        "Mexico",
        "Remote",
        "Latin America",
        "",
    ]
    cells = [
        "",
        "{“max_age_days”: 3}",
        '{"title_include": ["designer"], "source": {"url": "x", "max_pages": 2}}',
        '{"contries": ["US"]}',
        '{"max_age_days": "7"}',
        '{"max_age_days": -1}',
        '{"title_include": "engineer"}',
        '{"work_modes": ["remotely"]}',
        '{"flags": {"a": "b"}}',
        "{not json",
        "[1]",
        '{"source": {"queries": ["x"]}}',
        '{"drop_flags": ["nope"]}',
        '{"title_include": ["re:("]}',
    ]
    companies = ["Acme Inc.", "ACME, LLC", "Acme Labs", "Foo Co. Ltd", "Inc"]
    out_places = []
    for text in places:
        p = classify(text)
        out_places.append([text, p.work_mode, sorted(p.countries), p.worldwide])
    return {
        "default": default,
        "stamps": [
            [t.isoformat(), stamp(t)] for t in (NOW, datetime(2026, 7, 1, 5, 0, 0, tzinfo=UTC))
        ],
        "titles": [[t, rules.title_ok(t)] for t in titles],
        "flags": [[t, rules.flags_for(t)] for t in texts],
        "places": out_places,
        "companies": [[c, norm_company(c)] for c in companies],
        "cells": [[c, _accepted(default, c)] for c in cells],
    }


def _accepted(default: str, cell: str) -> bool:
    try:
        resolve(default, cell, RemoteRocketship.option_keys)
    except CriteriaError:
        return False
    return True


def _dump(data: Any) -> str:
    return json.dumps(data, indent=1, ensure_ascii=False)


def place_names() -> dict[str, Any]:
    return {
        "usStates": sorted(US_STATES),
        "stateCodes": sorted(STATE_CODES),
        "usNames": list(US_NAMES),
        "otherPlaces": OTHER_PLACES,
        "worldwide": list(WORLDWIDE),
        "remote": list(REMOTE),
    }


def files() -> dict[Path, str]:
    """Each file's full text."""
    ext = ROOT / "extension"
    return {
        # Not .json: Chrome can't restart a background worker that imports JSON.
        ext / "places.js": "// Written by tests/extension_cases.py.\nexport default "
        + _dump(place_names())
        + ";\n",
        ext / "hosts.js": "// Written by tests/extension_cases.py.\nexport default "
        + _dump({"jobBoards": sorted(JOB_BOARD_HOSTS), "notCompany": sorted(NOT_COMPANY_HOSTS)})
        + ";\n",
        ext / "tests/pages/rocketship.json": _dump(job_cases()) + "\n",
        ext / "tests/pages/rules.json": _dump(rule_cases()) + "\n",
    }


if __name__ == "__main__":
    for path, content in files().items():
        path.write_text(content, encoding="utf-8")
