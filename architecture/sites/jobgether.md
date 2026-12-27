# jobgether (Jobgether)

| | |
|---|---|
| Status | **live** every 6 h, one search per title phrase, read until the jobs are over 7 days old (`source.days`), at most 10 pages (`source.max_pages`, the API's limit). Live since 2026-12-10; refused us (HTTP 403) from about 2026-12-15 to 2026-12-24 |
| Method | documented public JSON API, no key: `POST https://jobgether.com/astroapi/ai/jobs.json` |
| `job_id` | `jg-` + the API's `id` |
| Company list needed | no |

## What the site is

A Belgian remote-first job aggregator: it "aggregates flexible and remote
job openings from around the world". Many listings come
from company career pages and ATS boards (Greenhouse, Lever, Ashby), which we
already read directly, so the overlap will be large. Its value is reach into
companies we don't list on our company boards. US-remote SWE volume was not
measured: the website answered our probe with 403 (below).

## Access

- **API docs:** <https://jobgether.com/developers> and
  <https://jobgether.com/astroapi/ai/jobs/docs>. "Public, unauthenticated GET
  endpoint to search current job listings" (`llms.txt`); "it is public and
  unauthenticated, needs no API key or signup". "We rate-limit at the edge
  rather than issuing keys, so keep request volume reasonable and cache what
  you can." For high volume they ask you to email support@jobgether.com first.
- **Login:** none for the API.

**Checked 2026-12-10:** `POST /api/v1/jobs` with our user agent answers 200
JSON. The US location slug is `united-states` (the 400 for an unknown slug
only points at the docs). First live dry run: 379 fetched, 104 passed
`_default`. The adapter uses `Http.post_json`, so no URL has a query string.

**Checked 2026-12-24:** `/api/v1/jobs` answers programs with a bot check. The
docs list `/astroapi/ai/jobs.json` as "the same handler, neither path
deprecated", `robots.txt` allows it by name, and it answers 200, so we use it.

**Terms:** the [terms of use](https://jobgether.com/terms-of-use) (2026-09-07)
forbid extracting content "by automated means (bots, scrapers, crawlers)". So we
read only the API they publish for programs, never the site's pages, and the
Chrome extension has no reader for it.

## How it would be fetched

Verified by a call on 2026-12-10:

```
POST https://jobgether.com/api/v1/jobs
{"keyword": "software engineer", "locations": ["<US slug>"],
 "remoteType": "full-remote", "sort": "date", "limit": 25, "page": 1}
```

- Parameters: `keyword`, `jobReferences` (job-function slugs such as
  `frontend-developer`), `locations` (country/continent/city slugs; the US
  slug must be read from a 400 response, which lists allowed values),
  `remoteType` (`full-remote`, `remote-first`, `hybrid`), `includeHybrid`,
  `industries`, `contractType`, `experience`, `salaryMin/Max`, `currency`,
  `sort` (`relevance` default, or `date`).
- Paging: `page` 1–10, `limit` ≤ 25 → at most 250 jobs per query;
  `pagination.hasMore` says whether to continue. No date filter.
- Fields: `id, title, company, url, location, remote, contractType,
  experience, salaryRange, jobFunctions, postedAt`.
- Apply link: none. "Each job's `url` is its Jobgether listing page, not an
  external apply link." `job_url` = the Jobgether page; the merger adds the
  company's link when another site has the same job.
- Posted date: `postedAt`. Remote/US: `remote` + `location`.
- Depth (checked 2026-12-27): `software engineer` has 6 pages of jobs from the last
  7 days, other titles 1. Stopping at the first page without a recent job gave 129
  wanted jobs in 29 calls; the earlier fixed 2 pages gave 78. Reading all 10 pages
  gave no more.
- Spellings differ here: `full stack` and `fullstack` share 2% of their jobs, so
  every spelling in `title_include` is searched.
- Interval: every 6 h, about 30 calls a run.

## Risks and solutions

| Risk | Handling |
|---|---|
| Edge blocks our user agent (403 seen on the website) | One check before building; if it fails, don't build |
| The API may move or be blocked again | Missing fields → `changed` status and a failed workflow (email) |
| Heavy overlap with Greenhouse/Lever/Ashby | Merger dedupes by company + title; keep Jobgether rows only as extra coverage |
| No company apply link | `job_url` = Jobgether page; merger fills the company link from other sites |
| Edge rate limit | About 30 calls per run, shared HTTP backoff on 429 |

## Plan

- Adapter: **API** (JSON, POST). Effort: **S**.
- Done when: the 403 check passes; one run returns US-remote SWE jobs with
  `postedAt`; `used_fields` cover `id, title, company, url, location,
  remote, postedAt`; a second run inside 6 h adds only new ids.

## References

| Link | What | Checked |
|---|---|---|
| <https://jobgether.com/developers> | API docs (`/api/v1/jobs`, params, limits) | 2026-12-10 |
| <https://jobgether.com/llms.txt> | "public and unauthenticated" API statement | 2026-12-10 |
