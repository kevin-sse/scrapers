# ashby

| | |
|---|---|
| Status | **live** 2026-12-07; how often = `interval_hours` of its `Scrapers` row (24). Design: [step2-sites.md](../step2-sites.md) |
| Code | [`src/scrapers/sources/ashby.py`](../../src/scrapers/sources/ashby.py) |
| Method | public JSON API, no key |
| `job_id` prefix | `ab-{id}` (UUID) |
| Company list needed | **yes** ([company-discovery.md](../company-discovery.md)) |

## How it's fetched

`GET https://api.ashbyhq.com/posting-api/job-board/{board}?includeCompensation=true`

- Whole board in one response (Ramp: 177 jobs, ~3 MB).
- Skip rows with `isListed: false`.
- Open-job count per board is a size signal: of 74 boards tested, 36 had ≤ 10
  open jobs.

## What the site gives

| Jobs column | Field | Notes |
|---|---|---|
| `title` | `title` | **trim it**: seen with a leading space |
| `job_url` | `jobUrl` | |
| `apply_links` | `applyUrl`, `jobUrl` | company form |
| `company_url` | `publicWebsite` in the page `https://jobs.ashbyhq.com/{board}` | not in the API: one request per company with a new job, at most 20 a run |
| `posted_at` | `publishedAt` | |
| `work_mode` | `workplaceType` | `Remote`, `Hybrid`, `OnSite`. Do **not** use `isRemote`: at Ramp it is `true` for all 140 hybrid jobs |
| country | `address.postalAddress.addressCountry` (e.g. `USA`), more in `secondaryLocations` | |
| `salary` | `compensation.compensationTierSummary` | e.g. `$211.4K – $290.6K • Offers Equity` |

## Check frequency

Full board each call (`complete`); polled through the shared company budget.

## Flags

No clearance field; `compensation` is structured when the company shows it.

## References

| What | Link | Checked |
|---|---|---|
| Public job posting API | <https://developers.ashbyhq.com/docs/public-job-posting-api> (`apiVersion` "1"); no rate limits on the page | 2026-12-04 |
