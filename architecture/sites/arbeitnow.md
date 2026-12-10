# arbeitnow (Arbeitnow)

| | |
|---|---|
| Status | researched 2026-12-10 — verdict: **SKIP** (almost no remote US software jobs) |
| Method | public JSON API, no key: `GET https://www.arbeitnow.com/api/job-board-api` |
| Company list needed | no |

## What the site is

A job board for Germany (Berlin-based, many German-language listings,
visa-sponsorship guides). The free API returns the same jobs.

**Unique value vs our sources:** none for us. Of 300 jobs in one page
(posted 2026-12-09 18:40 to 2026-12-10 14:31 UTC), 9 had `remote: true`
(locations Berlin, Homeoffice, Zürich, "Remote job"), and none of those was a
software role. No US jobs seen.

## Access

- **robots.txt:** `User-agent: *`, `Disallow:` (empty) plus
  `Disallow: /*?__hstc`. The API and `?page=` are allowed.
- **API terms** (in every response, `meta.terms`): "This is a free public API
  for jobs, please do not abuse. I would appreciate linking back to the site.
  By using the API, you agree to the terms of service present on
  Arbeitnow.com. For commercial use, please get in touch and propose a
  monthly fee in €."
- **Terms** (<https://www.arbeitnow.com/terms>), §2 Use License: "Permission
  is granted to temporarily download one copy of the materials … for
  personal, non-commercial transitory viewing only"; §11 API: "You also agree
  to providing a link back to Arbeitnow.com on your platform. We may revoke
  the permission to use API at any time." No clause on bots or scraping.
- **Bot protection seen:** none (3 requests, all 200). **Login:** none.

## How it would be fetched

```
GET https://www.arbeitnow.com/api/job-board-api        (tested, 2.3 MB)
```

- 300 jobs per page, newest first by `created_at` (Unix seconds); `?page=N`
  for more. One page ≈ 20 hours of postings.
- Fields: `slug, company_name, title, description` (HTML), `remote` (bool),
  `url, tags, job_types, location, created_at`. No salary, no country field.
- Remote/US: `remote == true`; there is no country, and nothing seen was US.

## Risks and solutions

Not built. A 2.3 MB response per call for ~0 matching jobs is not worth it.

## Plan

None. Recheck yearly in case it adds a country or remote-region filter.

## References

| Link | What | Checked |
|---|---|---|
| <https://www.arbeitnow.com/robots.txt> | allows all | 2026-12-10 |
| <https://www.arbeitnow.com/terms> | §2 Use License, §11 API | 2026-12-10 |
| <https://www.arbeitnow.com/api/job-board-api> | 300 jobs, 9 remote, 0 remote software | 2026-12-10 |
| <https://www.arbeitnow.com/blog/job-board-api> | API notes (linked from `meta.info`, not fetched) | 2026-12-10 |
