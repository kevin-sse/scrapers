# powertofly (PowerToFly)

| | |
|---|---|
| Status | researched 2026-12-10 — verdict: **NO** (no jobs in the HTML; they load from `/api/`, which robots.txt disallows) |
| Method | none usable |
| Company list needed | — |

## What the site is

A diversity-focused job board and events company. `/jobs/` has filters
for job type (On-site / Hybrid / Remote), date posted, experience level,
company and skills.

## Access

- **robots.txt** (`User-agent: *`): `Disallow: /api/*` (plus two event
  paths).
- **Terms:** not found. `/terms/` redirected to `/st/terms` (404) and
  `/terms-of-use` → 404; the page links only `/privacy-policy`.
- **Bot protection seen:** none. 5 requests → 200 or 404.
- **Login:** not needed to browse.

## Why NO

`/jobs/` and `/jobs/?keywords=Software+Engineering&location=Remote`
render the filter UI and "Loading more jobs..." with no job records, no
JSON-LD `JobPosting`, and no job data in the page. The page code calls
`/api/v1/...`, which robots.txt disallows.

## References

| Link | What | Checked |
|---|---|---|
| <https://powertofly.com/robots.txt> | `Disallow: /api/*` | 2026-12-10 |
| <https://powertofly.com/jobs/?keywords=Software+Engineering&location=Remote> | no jobs in HTML | 2026-12-10 |
