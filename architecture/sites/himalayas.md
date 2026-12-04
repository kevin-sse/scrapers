# himalayas

| | |
|---|---|
| Status | **planned**, roadmap step 2 |
| Code | `src/scrapers/sources/himalayas.py` (not built) |
| Method | public JSON API, no key (the homepage answers 403, the API 200) |
| `job_id` prefix | `him-` + first 12 hex of SHA-1 of the normalized `guid` |
| Company list needed | no |

## How it's fetched

- The browse feed `GET https://himalayas.app/jobs/api` gives at most **20
  jobs per call** out of ~120,000 (about 20 new every 12 minutes). Too big
  to page through.
- Use search: `GET https://himalayas.app/jobs/api/search?q={keyword}&country=US`.
  Other search parameters: **verify**.
- Paging: `?cursor={nextCursor}` (offset is deprecated).

## What the site gives

| Jobs column | Field | Notes |
|---|---|---|
| `job_id` | `guid` (the job's URL) | **verify** it stays the same when a title is edited |
| `apply_links` | `applicationLink` | remove `utm_source` |
| `posted_at` | `pubDate` | Unix seconds |
| country | `locationRestrictions[]` | empty = anywhere |
| `salary` | `minSalary`, `maxSalary`, `currency` | |
| other | `seniority[]`, `employmentType` | |

## Options (`criteria.source`)

| Key | Meaning | Default |
|---|---|---|
| `queries` | Search keywords, one call each | `["software engineer"]` |
| `max_pages` | Pages per query | `5` |

## Check frequency

The busiest planned site. Search results are capped by `max_pages`, so it
has a window, and the suggested interval will likely be short (a few
hours). Watch `window_h` and the "jobs may be missed" note after the first
day.
