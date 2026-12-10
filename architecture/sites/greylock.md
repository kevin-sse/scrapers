# greylock (Greylock portfolio jobs)

| | |
|---|---|
| Status | **live** since 2026-12-10, every 24 h (`sources/greylock.py`); row criteria `{"accept_unknown_country": false}` |
| Method | plain HTTP; Next.js page embeds the 60 newest jobs (unfiltered) in its flight data |
| `job_id` | `gl-` + the first 24 characters of the job's `id` (64-char hash) |
| Company list needed | no |

## What the site is

Greylock's own job board. `https://jobs.greylock.com/jobs` redirects to
`https://greylock.com/jobs/portfolio-jobs/` (not Getro or Consider).
1,734 jobs on 2026-12-10, 29 pages of 60.

## Access

- **robots.txt** (<https://greylock.com/robots.txt>, Cloudflare managed):
  `User-Agent: *` `Allow: /` with `Content-Signal: search=yes,ai-train=no,
  use=reference`; AI training crawlers (GPTBot, ClaudeBot, CCBot, …)
  `Disallow: /`. jobs.greylock.com's robots.txt says the same.
- **Terms:** none found. The footer links only `/privacy-policy`;
  `/terms-of-use/` → 404.
- **Bot protection seen:** none; 5 requests → 200 (pages are 1.8 MB).
- **Login:** not needed.

## How it would be fetched

```
GET https://greylock.com/jobs/portfolio-jobs/
```

- The 60 newest jobs across the portfolio, all functions and locations.
  On 2026-12-10 they reached back to 2026-12-04 (~6 days).
- Filters exist (`functions, seniorities, locations, workModes, skills,
  search, salaryMin, posted, remoteOnly`) and the server echoes URL values
  into the client filter state, but the embedded job list is a Suspense
  fallback rendered with default filters: with
  `?remoteOnly=true&functions=Engineering&locations=United+States` it was the
  same 60 jobs and `totalCount: 1734`. So filter in code.
- Of the 60, 31 were `workMode: remote` and 8 of those were tagged
  `Engineering` (several not software); expect only a few matches per run.
- Fields per job: `id, title, companyName, companyDomain, applyUrl` (ATS link
  with `utm_source`), `createdAt` (date only, `T00:00:00Z`), `functions`
  (e.g. `["Engineering"]`), `seniorities, skills, locations,
  normalizedLocations, workMode` (`remote`/`onsite`/`unknown`), `salary,
  salaryUsdYear, isIntern, stage` (e.g. "Series A"), `markets`. No headcount.
- `job_url` = `applyUrl` without the `utm_source` parameter.

## Risks and solutions

| Risk | Handling |
|---|---|
| Filters not applied server-side | Filter in code on `workMode`, `functions`, title, locations |
| 1.8 MB per request | Once every 24 h; the 60 jobs cover ~6 days |
| `createdAt` has no time | Use date; dedupe on `id` |
| Flight-data format | Locate `"jobs":[{` and JSON-decode; missing fields → `changed` |

## Plan

- Adapter: **page-json** (Next.js flight data), same parser shape as a16z.
  Effort: **S**.
- Fixture: `tests/fixtures/greylock.html` — from
  `https://greylock.com/jobs/portfolio-jobs/` (2026-12-10), trimmed to 5
  jobs (logo URL query strings removed) and 3 values per facet, wrapped as one
  `self.__next_f.push([1,"…"])` script.

## References

| Link | What | Checked |
|---|---|---|
| <https://greylock.com/robots.txt> | `Allow: /`, content signals | 2026-12-10 |
| <https://greylock.com/terms-of-use/> | 404; no terms linked | 2026-12-10 |
| <https://greylock.com/jobs/portfolio-jobs/> | 60 jobs embedded, total 1,734 | 2026-12-10 |
