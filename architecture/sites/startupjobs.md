# startupjobs (startup.jobs)

| | |
|---|---|
| Status | researched 2026-12-10 — verdict: **NO** (Cloudflare challenge on every page) |
| Method | none |
| Company list needed | — |

## What the site is

A large startup job board. Contents not seen: every page we tried is behind a
Cloudflare challenge.

## Access

- `GET https://startup.jobs/` → **403**, `cf-mitigated: challenge`, page
  title "Just a moment...". Same result as on 2026-12-07 (home and `/feed`).
  Probing stopped there (D36).
- `robots.txt` now loads (200) and is permissive for `User-agent: *`: it
  disallows only `*/apply$`, `/apply/*`, `/cdn-cgi/`, `/metrics/*`,
  `/reports/new`, `/login`, `/signup`, `/passwords`. It lists a sitemap at
  `https://cdn.startup.jobs/sitemaps/startupjobs/sitemap.xml.gz` (not
  fetched, since the site itself challenges us).
- Terms (`https://startup.jobs/terms`): could not be read; also 403.

So robots would allow reading, but the bot check says no. D36: no
workaround.

## Plan

- Adapter type: **none**.
- Revisit if the challenge goes away for plain requests, or if the site
  offers a feed or API. Its jobs mostly come from ATS boards we read
  directly.

## References

| Link | What | Checked |
|---|---|---|
| <https://startup.jobs/robots.txt> | 200, permissive | 2026-12-10 |
| <https://startup.jobs/> | 403 Cloudflare challenge | 2026-12-10 |
| <https://startup.jobs/terms> | 403 | 2026-12-10 |
