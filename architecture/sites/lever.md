# lever

| | |
|---|---|
| Status | **live** 2026-12-07; how often = `interval_hours` of its `Scrapers` row (12). Design: [step2-sites.md](../step2-sites.md) |
| Code | [`src/scrapers/sources/lever.py`](../../src/scrapers/sources/lever.py) |
| Method | public JSON API, no key |
| `job_id` prefix | `lv-{id}` (UUID) |
| Company list needed | **yes** ([company-discovery.md](../company-discovery.md)) |

## How it's fetched

`GET https://api.lever.co/v0/postings/{company}?mode=json`

- All postings in one response (Spotify: 103). `skip`/`limit` work if ever needed.
- A wrong company name returns `404 {"ok":false,...}`: a company error, not a site error.
- The payload has no company name: it comes from the `_companies` tab.

## What the site gives

| Jobs column | Field | Notes |
|---|---|---|
| `title` | `text` | |
| `job_url` | `hostedUrl` | |
| `apply_links` | `applyUrl`, `hostedUrl` | company form |
| `posted_at` | `createdAt` | Unix milliseconds |
| `work_mode` | `workplaceType` | `remote`, `hybrid`, `on-site`, `unspecified` |
| country | `country` | ISO code |
| `location` | `categories.allLocations` or `categories.location` | |
| `salary` | `salaryRange` {min, max, currency, interval} | when present |
| description | `descriptionPlain` + `additionalPlain` + `lists[].content` | |

## Check frequency

Full board each call (`complete`); polled through the shared company budget.

## Flags

No clearance field. `level`, `commitment` and `team` can be filtered on
(`level` = seniority).

## References

| What | Link | Checked |
|---|---|---|
| Postings API docs | <https://github.com/lever/postings-api> | 2026-12-04 |
| Parameters | `skip, limit, location, commitment, team, department, level, group, mode=json`; `workplaceType` and `country` are returned but can't be filtered | 2026-12-04 |
| Terms (from the docs) | published postings "may be scraped by third parties"; no limit stated for reads | 2026-12-04 |
