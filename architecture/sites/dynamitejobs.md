# dynamitejobs (Dynamite Jobs)

| | |
|---|---|
| Status | **live** since 2026-12-10, every 12 h (`sources/dynamitejobs.py`); featured and promoted jobs are left out of the window measurement |
| Method | page data: `window.__PINIA_STATE__` on `https://dynamitejobs.com/category/remote-development-jobs` (20 newest jobs) |
| `job_id` | `dyn-` + the job's `id` |
| Company list needed | no |

## What the site is

A remote-only job board that "thoroughly checked all online listings to
ensure you only browse legitimate, paid, and 100% remote jobs", plus a
recruiting service for LATAM hires. Most jobs are copied from company ATS
boards (`source: "external"`, `createdVia: "admin"`); a few are posted by
employers (`source: "user"`).

**Unique value vs our sources:** low to medium. Many jobs are from companies
we read on Greenhouse / Lever / Ashby (Reddit, Docker, Snowflake, Tailscale),
but some are not on our lists (Replicant, Raya, 9amHealth, ZoomInfo,
Anaconda). Salary is filled when the company publishes it.

## Access

- **robots.txt** (`User-agent: *`): disallows `/api/` (except
  `/api/jobs-search-key`), `/form/`, `/webhook/`, `/job-edit/`, dashboards,
  `/admin/`, `/app/`. Category pages `/category/…` and job pages
  `/company/…/remote-job/…` are allowed. Many SEO bots and
  "PersonalJobAlertBot" are blocked by name; it says they also get a 403 by
  user agent. Our agent is not on the list.
- **Terms** (<https://dynamitejobs.com/terms-and-conditions>, "Last updated:
  December 16, 2020"): a generic template about subscriptions and billing.
  No clause on automated access, bots or scraping.
- **Bot protection seen:** no 403 or challenge. 2 of 6 requests failed with
  a TLS reset (`SSL_ERROR_SYSCALL`); the same request worked when repeated
  later. The same reset hit nodesk.co and jobspresso.co once each in the
  same session, so it may be our network. Retry once with a pause.
- **Login:** none for category and job pages.
- **Not used:** `/remote-jobs` loads its jobs in the browser from a hosted
  search index, using a key from `/api/jobs-search-key`. That is a key the
  site hands to its own page; we don't call it. `/feed/rss.xml` is the blog,
  not jobs (newest item 2025-03-25).

## How it would be fetched

```
GET https://dynamitejobs.com/category/remote-development-jobs      (tested, 276 KB)
```

- `window.__PINIA_STATE__ = "<JSON string>"`: parse the string, then the
  JSON. `categoryJobs.jobs` holds 20 jobs. Paging (`?page=2`) not tested.
- Fields: `id, slug, title, shortDescription, company{name, username,
  usernameLow}, locationSlugs` (country codes such as `US`, `CA`, `GB`, or
  regions such as `latinamerica`, `europe`, `apac`), `publishedAt`,
  `updatedAt`, `expiresAt` (Unix ms), `salary{from, to, currency, type,
  public}`, `skills, type` (full-time …), `source, createdVia,
  flags.isFeatured`.
- `job_url` = `https://dynamitejobs.com/company/{company.usernameLow}/remote-job/{slug}`.
  No direct apply link in the list.
- Remote: every job is remote. US: `"US" in locationSlugs`.
- Order: featured / employer-posted jobs first (one from 2026-11-24), then
  admin batches (2026-12-08 06:00, 2026-12-10 04:00 UTC). The 20 reach back
  about 2 days.
- Volume: the category includes IT admins, sales and solutions engineers.
  11 of 20 were US; about 5 were software roles in ~2 days: **~2–3 a day**.
- Interval: every 12 h, 1 request.

Fixture: `tests/fixtures/dynamitejobs.html` (the `__PINIA_STATE__` script
with 5 of the 20 jobs, in a minimal HTML shell).

## Risks and solutions

| Risk | Handling |
|---|---|
| Only 20 jobs, batches of ~10 | Poll every 12 h; `window_h` shows misses |
| Featured jobs pinned at the top | Dedupe by `id`; don't treat them as new |
| Double-encoded JSON in a script | Parse twice; test with the fixture |
| TLS resets | One retry after 30 s; report the error otherwise |
| Overlap with ATS boards | Merger dedupes |

## Plan

- Adapter: **page-json** (`__PINIA_STATE__`). Effort: **S**.
- Done when: one run reads 20 jobs; only `US` jobs pass; `job_id` stable.

## References

| Link | What | Checked |
|---|---|---|
| <https://dynamitejobs.com/robots.txt> | allows `/category/`; blocks `/api/` | 2026-12-10 |
| <https://dynamitejobs.com/terms-and-conditions> | no automation clause (2020) | 2026-12-10 |
| <https://dynamitejobs.com/category/remote-development-jobs> | 20 jobs in page JSON | 2026-12-10 |
| <https://dynamitejobs.com/remote-jobs> | no jobs in HTML (search index) | 2026-12-10 |
| <https://dynamitejobs.com/feed/rss.xml> | blog feed only | 2026-12-10 |
