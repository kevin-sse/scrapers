# hiringcafe (Hiring Cafe)

| | |
|---|---|
| Status | researched 2026-12-10 — verdict: **NO** (Cloudflare bot challenge) |
| Method | none |
| Company list needed | — |

## What the site is

A job search engine that reads company career pages and ATS boards
directly (Greenhouse, Lever, Ashby, Workday and others). `hiring.cafe` now
redirects to `hiringcafe.com`. Most of its jobs we already get from company
boards; its value would be breadth across companies we don't list.

## Access

- **Bot protection:** `https://hiring.cafe/` → `hiringcafe.com` → **403**,
  Cloudflare "Just a moment… Enable JavaScript and cookies to continue"
  challenge. Probing stopped (D36). The registry's 2026-12-03 result was the
  same.
- **robots.txt** (200): allows `/jobs`, `/job/`, `/recently-posted-jobs`;
  disallows `/*?searchState=*`, `/*?page=*`, `/*&page=*` (the search and
  paging URLs), `/viewjob/`, `/api/applyclick/`, `/company/`. Lists six job
  sitemaps (e.g. `/jobs-sitemap.xml`, `/job-posting-sitemap.xml`). Not
  fetched, since the site challenges automated readers.
- **Terms:** `https://hiringcafe.com/terms-and-conditions` → 403 to our
  reader too; not read.

## Risks and solutions

Nothing to build. Its jobs come from ATS boards we read directly; add a
missing company to our board lists instead.

## Plan

- Adapter: **none**. Recheck only if Hiring Cafe publishes an API or feed.

## References

| Link | What | Checked |
|---|---|---|
| <https://hiringcafe.com/> | 403 Cloudflare challenge | 2026-12-10 |
| <https://hiringcafe.com/robots.txt> | search/paging URLs disallowed | 2026-12-10 |
| <https://hiringcafe.com/terms-and-conditions> | 403, not read | 2026-12-10 |
