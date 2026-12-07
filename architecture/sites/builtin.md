# builtin (Built In)

| | |
|---|---|
| Status | **live** 2026-12-07; how often = `interval_hours` of its `Scrapers` row (12). Design: [step2-sites.md](../step2-sites.md) |
| Terms | Community Terms §3(f) forbid bots and scrapers; robots.txt allows `/jobs`. The owner keeps the site (D34): public list pages only, twice a day, no workaround if blocked |
| Code | [`src/scrapers/sources/builtin.py`](../../src/scrapers/sources/builtin.py) |
| Method | HTML list pages, no feed or API; job cards read by their `data-id` markers |
| `job_id` | `bi-` + the card's job id |
| Company list needed | no |

## How it's fetched

`GET https://builtin.com/jobs/remote/dev-engineering?page=N` (option `path`),
pages 1 to `max_pages` (default 3), 25 cards a page, newest first.

## What the page gives (per card)

| Jobs column | Where | Notes |
|---|---|---|
| `title`, `job_url` | `data-id="job-card-title"` link | Built In's own page; no company link (Easy Apply jobs apply on Built In) |
| `company`, `company_url` | `data-id="company-title"` | `company_url` is the Built In company page |
| `work_mode` | label `Remote`, `Hybrid`, `In-Office`; "X or Remote" counts as remote | |
| `location` | the location label, or the "2 Locations" tooltip's list | |
| `salary` | e.g. `125K-140K Annually` | |
| `posted_at` | "3 Days Ago" → today minus 3 days | rounded by the site, can be off by a day |

The markers `job-card`, `job-card-title`, `company-title` and the age are
the adapter's "fields": a page without one shows `changed`.

## History

- 2026-12-07: built; first runs on the timer.
