# builtin (Built In)

| | |
|---|---|
| Status | **live** 2026-12-07; how often = `interval_hours` of its `Scrapers` row (12). Design: [step2-sites.md](../step2-sites.md) |
| Code | [`src/scrapers/sources/builtin.py`](../../src/scrapers/sources/builtin.py) |
| Method | HTML list pages, no feed or API; job cards read by their `data-id` markers |
| `job_id` | `bi-` + the card's job id |
| Company list needed | no |

## How it's fetched

`GET https://builtin.com/jobs/remote/dev-engineering?page=N` (option `path`),
pages 1 to `max_pages` (default 3), 25 cards a page, newest first. `source.url`, a
search address copied from the site, replaces `path`; its filters are followed (checked
2026-12-27 with `search` and `daysSinceUpdated`).

## What the page gives (per card)

| Jobs column | Where | Notes |
|---|---|---|
| `title`, `job_url` | `data-id="job-card-title"` link | Built In's own page; no company link (Easy Apply jobs apply on Built In) |
| `company` | `data-id="company-title"` | `company_url` stays blank: cards and job pages link only to Built In's own company page |
| `work_mode` | label `Remote`, `Hybrid`, `In-Office`; "X or Remote" counts as remote | |
| `location` | the location label, or the "2 Locations" tooltip's list | |
| `salary` | e.g. `125K-140K Annually` | |
| `posted_at` | "3 Days Ago" → today minus 3 days; also "Yesterday" and "One Month Ago" (30 days). `last_counts` notes `no date N` for labels we can't read | rounded by the site, can be off by a day |

The markers `job-card`, `job-card-title`, `company-title` and the age are
the adapter's "fields": a page without one shows `changed`.

## History

- 2026-12-07: built; first runs on the timer.
