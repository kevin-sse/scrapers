# workingnomads

| | |
|---|---|
| Status | **planned**, roadmap step 2 |
| Code | `src/scrapers/sources/workingnomads.py` (not built) |
| Method | public JSON API, no key |
| Company list needed | no |

## How it's fetched

`GET https://www.workingnomads.com/api/exposed_jobs/` answered 200 on
2026-12-03.

To check before building: the fields, how many jobs it returns (the
window), whether it can be filtered by category, the terms, and a stable id.
