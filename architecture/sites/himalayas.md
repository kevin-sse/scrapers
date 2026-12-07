# himalayas

| | |
|---|---|
| Status | **live** 2026-12-07; how often = `interval_hours` of its `Scrapers` row (6). Design: [step2-sites.md](../step2-sites.md) |
| Code | [`src/scrapers/sources/himalayas.py`](../../src/scrapers/sources/himalayas.py) |
| Method | public JSON API, no key (the homepage answers 403, the API 200) |
| `job_id` prefix | `him-` + first 12 hex of SHA-1 of the normalized `guid` |
| Company list needed | no |

## How it's fetched

- The browse feed `GET https://himalayas.app/jobs/api` gives at most **20
  jobs per call** out of ~120,000 (about 20 new every 12 minutes). Too big
  to page through.
- Use search: `GET https://himalayas.app/jobs/api/search?q={keyword}&country=US`.
  Other documented parameters: `worldwide`, `exclude_worldwide`,
  `ai_training=hide`, `seniority`, `employment_type`, `company`,
  `timezone`, `sort=recent`, `page`. No date filter.
- Stop paging on an empty page, not on `totalCount`; de-duplicate on `guid`.
- Limits: a free key gives 60 requests/minute and 10,000/day; without a key
  the limits are lower and unstated. Responses are cached for an hour or more.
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
| `queries` | Search keywords, one call each | the plain phrases of `title_include` |
| `max_pages` | Pages per query | `5` |

## Check frequency

The busiest planned site. Search results are capped by `max_pages`, so it
has a window, and the suggested interval will likely be short (a few
hours). Watch `window_h` and the "jobs may be missed" note after the first
day.

## Flags

`seniority[]` and `minSalary`/`maxSalary` are structured. No clearance or
citizenship field; flags come from text. `ai_training=hide` removes
AI-training gigs at the source.

## References

| What | Link | Checked |
|---|---|---|
| API docs | <https://himalayas.app/api>; OpenAPI spec <https://himalayas.app/docs/openapi.json> | 2026-12-04 |
| Terms | <https://himalayas.app/terms>: general terms (§30, §93) ban scraping and bots, but **§30A allows the API, feeds and MCP server** within the documented limits | 2026-12-04 |
| API rules | use `applicationLink` unchanged; link to Himalayas; show jobs only on your own sites; don't pass them to aggregators; remove expired jobs (`expiryDate`) | 2026-12-04 |
| Changelog | in the response's `comments` field (cursor paging added 2026-08-21) | 2026-12-04 |
