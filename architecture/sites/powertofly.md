# powertofly (PowerToFly)

| | |
|---|---|
| Status | researched 2026-12-10 — verdict: **NO** (no jobs in the HTML; they load from `/api/`) |
| Method | none usable |
| Company list needed | — |

## What the site is

A diversity-focused job board and events company. `/jobs/` has filters
for job type (On-site / Hybrid / Remote), date posted, experience level,
company and skills.

## Access

- **Login:** not needed to browse.

## Why NO

`/jobs/` and `/jobs/?keywords=Software+Engineering&location=Remote`
render the filter UI and "Loading more jobs..." with no job records, no
JSON-LD `JobPosting`, and no job data in the page. The page code calls
`/api/v1/...`.

## References

| Link | What | Checked |
|---|---|---|
| <https://powertofly.com/jobs/?keywords=Software+Engineering&location=Remote> | no jobs in HTML | 2026-12-10 |
