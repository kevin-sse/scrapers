# indeed (Indeed)

| | |
|---|---|
| Status | researched 2026-12-10 — verdict: **NO** (bot check) |
| Method | none |
| `job_id` | — |
| Company list needed | — |

## What the site is

The largest US job search site: every role, every company size, many jobs
posted straight to Indeed (no ATS link). Unique value would be high.

## Access

- **robots.txt** (`User-agent: *`): `Allow: /`, with search paging
  allowed up to `start=90`; disallows `/*?rss`, `/advanced_search`, many
  country job paths and company sub-pages.
- **Search page** `GET /jobs?q=software+engineer&l=remote` with our user
  agent: **403**, page title "Security Check - Indeed.com" (Cloudflare
  challenge). Probing stopped there.
- **Old RSS feed** (`/rss?q=…`): 404; it was retired, and robots.txt
  disallows it anyway.
- **API:** Indeed's job-search publisher API was closed to new publishers
  years ago; current Indeed APIs are for employers and ATS partners
  (posting and applying), not for reading listings.

## Verdict

**NO.** The search page answers with a bot check; under D36 we don't get
around it (no browser tricks, proxies, borrowed sessions or challenge
solving). Indeed jobs that came from a company ATS still reach us through
the Greenhouse, Lever and Ashby boards and company discovery.

Revisit only if Indeed offers a reading API to individuals.

## References

| Link | What | Checked |
|---|---|---|
| <https://www.indeed.com/robots.txt> | rules above | 2026-12-10 |
| <https://www.indeed.com/jobs?q=software+engineer&l=remote> | 403 "Security Check" | 2026-12-10 |
