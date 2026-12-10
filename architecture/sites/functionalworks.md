# functionalworks (Functional Works / WorksHub)

| | |
|---|---|
| Status | researched 2026-12-10 — verdict: **SKIP** (all 259 listings are 127 days old: a frozen import; terms forbid scraping) |
| Method | none. `functional.works-hub.com` redirects to `works-hub.com`; jobs are server-rendered HTML |
| Company list needed | — |

## What the site is

WorksHub, relaunched (terms "Version 1.0 Effective 30 July 2026") as one
board for AI, blockchain, functional, JavaScript, Go, Python and Java
"communities", with referral bounties. `https://works-hub.com/functional`
shows 124 functional roles; `https://works-hub.com/jobs` shows **259 roles**
(210 Remote, 47 Onsite, 4 Hybrid). Every one of the 259 shows the same age,
"127 d", so the board looks like a one-time import with no new postings
since. Remote roles do not say which countries are eligible.

**Unique value vs our sources:** none at present (no new jobs). Revisit if
ages start to vary.

## Access

- **robots.txt** (`works-hub.com`): `Allow: /`; sitemap
  `https://works-hub.com/sitemap.xml`.
- **Terms** (<https://works-hub.com/terms>, section 2 "What you must not
  do"): "Scrape, resell or redistribute candidate data, job listings or
  platform content."
- **Bot protection seen:** none (4 requests, all 200).
- **Login:** not needed to browse.

## How it would be fetched (findings)

- `GET https://works-hub.com/jobs` → 200, 1.4 MB server HTML listing all 259
  roles: company, title, tagline, tags, salary, Remote/Onsite/Hybrid, age.
  One `ld+json` (Organization only); page data is a TanStack router stream,
  not plain JSON.
- `GET https://functional.works-hub.com/` → redirect to
  `works-hub.com/jobs/search` → 404 "Job not found".

## Risks and solutions

Nothing to build: no flow of new jobs, and the terms forbid scraping.

## Plan

None. Recheck in 3 months.

## References

| Link | What | Checked |
|---|---|---|
| <https://works-hub.com/robots.txt> | `Allow: /` | 2026-12-10 |
| <https://works-hub.com/terms> | "Scrape … job listings" prohibited (effective 2026-07-30) | 2026-12-10 |
| <https://works-hub.com/jobs> | 259 roles, all "127 d" old | 2026-12-10 |
| <https://works-hub.com/functional> | 124 functional roles | 2026-12-10 |
