# jobgether (Jobgether)

| | |
|---|---|
| Status | **blocked**: the API answers HTTP 403 to every request since at least 2026-12-15, from GitHub and from a home connection. Row turned off 2026-12-21. Before: **live** since 2026-12-10, every 6 h, 2 pages per title phrase (`source.max_pages`) |
| Method | documented public JSON API, no key: `POST https://jobgether.com/api/v1/jobs` |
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
- Window: newest first with `sort=date`; 2–3 pages should cover a day.
- Interval: every 6 h, 2–3 calls a run.

## Risks and solutions

| Risk | Handling |
|---|---|
| Edge blocks our user agent (403 seen on the website) | One check before building; if it fails, don't build |
| Old `/astroapi/` path already retired; API may move again | Missing fields → `changed` status and a failed workflow (email) |
| Heavy overlap with Greenhouse/Lever/Ashby | Merger dedupes by company + title; keep Jobgether rows only as extra coverage |
| No company apply link | `job_url` = Jobgether page; merger fills the company link from other sites |
| Edge rate limit | 2–3 calls per run, shared HTTP backoff on 429 |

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
