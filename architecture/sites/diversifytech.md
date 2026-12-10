# diversifytech (Diversify Tech)

| | |
|---|---|
| Status | researched 2026-12-10 — verdict: **NO** (job board refuses connections; API needs unknown parameters) |
| Method | none |
| Company list needed | no |

## What the site is

A newsletter and community "connecting marginalized folks in tech with
career opportunities". `diversifytech.co/job-board/` redirects to
`www.diversifytech.com/job-board/`, a Vue app shell; the app links to a
separate board at `https://jobs.diversifytech.com`.

**Unique value vs our sources:** low. A small, curated board; its
employers mostly post on their own ATS boards too.

## Access

- `www.diversifytech.com/robots.txt` → TLS connection reset. Pages on that
  host are an empty app shell (`<div id="app">`); the bundle shows Airtable
  embeds for talent lists, no job data.
- `jobs.diversifytech.com/robots.txt` (`User-agent: *`): `Allow: /`,
  `Disallow: /api/`, `Allow: /api/jobs$`, `Allow: /api/jobs?`,
  `Crawl-delay: 1`.
- `GET https://jobs.diversifytech.com/api/jobs` → 200
  `{"success":false,"error":"validation"}` (rate-limit headers: 600 per
  window). The required parameters are undocumented.
- `GET https://jobs.diversifytech.com/` → TLS connection reset, twice.
- Terms: not read (board home unreachable).
- 8 requests used; stopped.

## How it would be fetched

Not designed. Robots explicitly allows `/api/jobs`, so if the board's
platform documents its parameters this could become a small JSON adapter.

## Risks and solutions

The board home resets our connections; treated as blocked.

## Plan

None now. Recheck once a quarter; if the home page answers, read the terms
and the page's own `/api/jobs?…` call. Effort then: S.

## References

| Link | What | Checked |
|---|---|---|
| <https://www.diversifytech.co/job-board/> | 301 → app shell, no jobs | 2026-12-10 |
| <https://jobs.diversifytech.com/robots.txt> | `/api/jobs` allowed | 2026-12-10 |
| <https://jobs.diversifytech.com/api/jobs> | validation error without params | 2026-12-10 |
