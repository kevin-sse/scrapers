# remoteio (Remote.io)

| | |
|---|---|
| Status | researched 2026-12-10 — verdict: **NO** (browser-only app, list API blocked by robots, bot gate) |
| Method | none |
| Company list needed | no |

## What the site is

A remote-job board and talent platform ("Work. Live. Anywhere."). Its
active-jobs sitemap lists 9,217 jobs: 1,681 `software-development`, 338
`devops-sysadmin`, 182 `data`.

**Unique value vs our sources:** low to medium; a general remote aggregator
overlapping Remotive, Himalayas, Jobgether and company boards.

## Access

- **robots.txt** (`User-agent: *`): `Allow: /`; `Disallow: /api/` except
  `Allow: /api/v2/jobs/*$` (one job by id), `/api/profiles/*$`, `/api/seo`.
  Job list endpoints are disallowed.
- **Pages:** every page (home, `/terms`) is a 6 KB single-page-app shell;
  content renders in the browser. Terms could not be read.
- **Bot protection:** the app bundle has a "page gate" with Cloudflare
  Turnstile, webdriver and bot detection for non-verified crawlers.
- `sitemap-active-jobs.xml` (2.1 MB) → 200: job URLs
  `/remote-jobs/<category>/<slug>-<id>` with a `lastmod` date only.
- One test of the allowed `GET /api/v2/jobs/3989851` failed with a TLS
  connection reset; probing stopped (7 requests).

## How it would be fetched

Not designed. The only robots-allowed route would be the sitemap plus one
API call per job, and that call was refused.

## Risks and solutions

Bot gate plus TLS resets: any workaround would be evasion. None tried.

## Plan

None. Recheck once a quarter.

## References

| Link | What | Checked |
|---|---|---|
| <https://remote.io/robots.txt> | `/api/` disallowed, single-job path allowed | 2026-12-10 |
| <https://remote.io/sitemap-active-jobs.xml> | 9,217 active job URLs | 2026-12-10 |
| <https://remote.io/terms> | app shell, text not served | 2026-12-10 |
