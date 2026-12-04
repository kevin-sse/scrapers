# lever

| | |
|---|---|
| Status | **planned**, roadmap step 2 |
| Code | `src/scrapers/sources/lever.py` (not built) |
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
