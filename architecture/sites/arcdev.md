# arcdev (Arc.dev remote jobs)

| | |
|---|---|
| Status | researched 2026-12-10 — verdict: **SKIP** (stale, mostly non-US or non-software; terms also forbid scraping) |
| Method | plain HTTP would work: `__NEXT_DATA__` → `props.pageProps.arcJobs` and `externalJobs` |
| `job_id` | `arc-` + `randomKey`, if ever built |
| Company list needed | no |

## What the site is

A remote-developer marketplace. `/remote-jobs` shows 30 "Arc" jobs
(Arc's own clients: mostly part-time or contract, worldwide, hourly
rates) and 30 "external" jobs imported from ATS boards
(`totalExternalJobCount: 1321`).

## Access

- **robots.txt** (`User-agent: *`): `Allow: /`; disallows only
  `/resume/builder/`, `/cookies`, `/privacy`. `Crawl-Delay: 10` for
  AhrefsBot and ClaudeBot.
- **Terms** (<https://arc.dev/terms>): you may not "(k) deep-link, use
  software, devices, scripts, robots, or other means to access, scrape,
  crawl, or spider the Platform, or repeatedly access it for monitoring
  purposes; (l) … access it by any means other than through provided
  interfaces". No public API.
- **Bot protection seen:** none. 3 requests → 200. **Login:** none to view.

## Why skip

- Fields: `title, jobType, postedAt` (Unix), `requiredCountries`
  (ISO list; empty = worldwide), `company.name`, `categories`,
  min/max salary or hourly rate.
- Freshness: on 2026-12-10 the newest external job was from 2026-12-01
  (`/remote-jobs`) and the category page
  `/remote-jobs/software-development` (500 external jobs) had the same
  9-day-old top; its 30 jobs included marketing, design and
  German-language roles. Arc's own 30 jobs were worldwide part-time
  contracts.
- Matching remote US software jobs: well under 1 a day; the external jobs
  come from ATS boards we already read.
- Terms forbid scraping, so even the small gain would need owner sign-off.

## References

| Link | What | Checked |
|---|---|---|
| <https://arc.dev/robots.txt> | `Allow: /` | 2026-12-10 |
| <https://arc.dev/terms> | clause (k) and (l) | 2026-12-10 |
| <https://arc.dev/remote-jobs> | 30 + 30 jobs, `totalExternalJobCount` 1321 | 2026-12-10 |
| <https://arc.dev/remote-jobs/software-development> | 500 external, newest 2026-12-01 | 2026-12-10 |
