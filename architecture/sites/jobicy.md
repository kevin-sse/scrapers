# jobicy

| | |
|---|---|
| Status | **live** 2026-12-07; how often = `interval_hours` of its `Scrapers` row (3). Design: [step2-sites.md](../step2-sites.md) |
| Code | [`src/scrapers/sources/jobicy.py`](../../src/scrapers/sources/jobicy.py) |
| Method | public JSON API, no key |
| Company list needed | no |

## How it's fetched

`GET https://jobicy.com/api/jobs` — the current endpoint. The
`/api/v2/remote-jobs` URL we probed on 2026-12-03 is flagged legacy in its
own response (`migrationNotice`).

- Parameters: `count` (1–100), `cursor` (valid 24 h), `geo`, `industry`,
  `level`, `type`, `employer` (comma = OR), `tag` (keyword in title and
  description, 2–140 characters), `order`. No date parameter.
- Coverage: only the last 7 days, with a 3-hour delay.
- Limits: 30 requests/second per IP, but poll **at most hourly and not at
  minute :00**.
- Id: `id` (number) → `job_id` `jcy-{id}`.

## What the API gives

Per job: `id, url, jobSlug, jobTitle, companySlug, companyName,
companyLogo, jobIndustry, jobType, jobTypeSlugs, jobLevelSlugs, jobGeo,
jobLevel, jobExcerpt, jobDescription, pubDate, expiryDate, salaryMin,
salaryMax, salaryCurrency, salaryPeriod`.

No website: `company_url` comes from the job page's JobPosting data
(`hiringOrganization.sameAs`), read once per company with a new job, at most
20 pages a run.

## Flags

`jobLevel` and salary are structured. No clearance or citizenship field.

## References

| What | Link | Checked |
|---|---|---|
| API docs | <https://jobicy.com/jobs-rss-feed> (`jobi.cy/apidocs` redirects there); docs updated 2026-11-26, `apiVersion` 2.4.1 | 2026-12-04 |
