# workingnomads

| | |
|---|---|
| Status | **live** 2026-12-07; how often = `interval_hours` of its `Scrapers` row (168). Design: [step2-sites.md](../step2-sites.md) |
| Code | [`src/scrapers/sources/workingnomads.py`](../../src/scrapers/sources/workingnomads.py) |
| Method | public JSON API, no key |
| Company list needed | no |

## How it's fetched

`GET https://www.workingnomads.com/api/exposed_jobs/` answered 200 on
2026-12-03.

To check before building: the fields, how many jobs it returns (the
window), whether it can be filtered by category, the terms, and a stable id.

## What the API gives (2026-12-04)

A list of ~38 jobs with `url, title, description, company_name,
category_name, tags, location, pub_date`. No parameters, no paging, no id
field (the `job_id` would be a hash of `url`). No salary or clearance fields.

## References

| What | Link | Checked |
|---|---|---|
| API docs | none found (`/api` and `/terms` return 404) | 2026-12-04 |
| robots.txt | `Disallow:` with nothing listed (nothing blocked) | 2026-12-04 |

No published terms were found. Look again before building.
