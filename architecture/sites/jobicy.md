# jobicy

| | |
|---|---|
| Status | **planned**, roadmap step 2 |
| Code | `src/scrapers/sources/jobicy.py` (not built) |
| Method | public JSON API, no key |
| Company list needed | no |

## How it's fetched

`GET https://jobicy.com/api/v2/remote-jobs?count={n}&tag=software`
answered 200 on 2026-12-03.

To check before building: the maximum `count`, the other filters
(geo, industry), the fields, the terms, and a stable id.
