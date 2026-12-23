# remoteio (Remote.io)

| | |
|---|---|
| Status | researched 2026-12-10 — verdict: **NO** (browser-only app, bot gate) |
| Method | none |
| Company list needed | no |

## What the site is

A remote-job board and talent platform ("Work. Live. Anywhere."). Its
active-jobs sitemap lists 9,217 jobs: 1,681 `software-development`, 338
`devops-sysadmin`, 182 `data`.

**Unique value vs our sources:** low to medium; a general remote aggregator
overlapping Remotive, Himalayas, Jobgether and company boards.

## Access

- **Pages:** every page (home, `/terms`) is a 6 KB single-page-app shell;
  content renders in the browser.
- `sitemap-active-jobs.xml` (2.1 MB) → 200: job URLs
  `/remote-jobs/<category>/<slug>-<id>` with a `lastmod` date only.
- One test of `GET /api/v2/jobs/3989851` failed with a TLS
  connection reset.

## How it would be fetched

Not designed. The possible route is the sitemap plus one
API call per job, and that call was refused.

## Risks and solutions

Bot gate plus TLS resets.

## Plan

None. Recheck once a quarter.

## References

| Link | What | Checked |
|---|---|---|
| <https://remote.io/sitemap-active-jobs.xml> | 9,217 active job URLs | 2026-12-10 |
