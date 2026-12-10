# startupjobsnyc (StartupJobs.nyc)

| | |
|---|---|
| Status | researched 2026-12-10 — **DISCOVERY**: NYC office jobs, almost no remote; good list of ~390 NYC startups |
| Method | plain HTTP; sitemap (company and job URLs); job pages carry JSON-LD and the ATS link |
| Company list needed | no |

## What the site is

A curated board of jobs at New York City startups, built on **Framer**
("updated 4× daily"). Its FAQ data said: "As of December 10, 2026,
StartupJobs.nyc lists 1887 open startup jobs at 389 New York City startups,
with 707 posted in the last 7 days." Every job seen was located in New York;
the browse and `/engineer-jobs` pages showed no remote jobs.

## Access

- **robots.txt**: `User-agent: *`, `Allow: /`.
- **Terms:** no terms page linked from the site or listed in the sitemap.
- **Bot protection:** none; 5 requests → 200. No login.

## How it would be fetched

```
GET https://startupjobs.nyc/sitemap.xml
```

- Sitemap (222 KB): **392 `/companies/{slug}`** and **1,887 `/jobs/{slug}`**
  URLs, no `lastmod`.
- `/browse` and `/engineer-jobs` (~1 MB Framer HTML each) show 40 jobs with
  company, title, type, location and date, but no ATS link.
- Job page `/jobs/{slug}` has JSON-LD `JobPosting` (`title, datePosted,
  validThrough, employmentType, hiringOrganization.name, jobLocation`
  (New York, NY, US), `baseSalary`) and an apply link straight to the ATS,
  e.g. `https://jobs.ashbyhq.com/ramp/…`.
- Remote/US: no remote field; jobs are NYC on-site/hybrid. **~0 matching
  jobs a day.**

## Risks and solutions

| Risk | Handling |
|---|---|
| No remote jobs | Not a job source |
| Company slugs are not ATS names | Treat slugs like YC slugs: try each on Ashby/Greenhouse/Lever; NYC startups often also hire remote on those boards |
| Job pages cost one request each | Only for slugs that fail the guess, and at a slow pace |

## Plan

- No job scraper. Discovery: read the sitemap monthly, feed new company slugs
  to the board-name guesser. Effort: **S**.

Fixture: `tests/fixtures/startupjobsnyc.xml` — `https://startupjobs.nyc/sitemap.xml`
trimmed to 3 company and 2 job URLs.

## References

| Link | What | Checked |
|---|---|---|
| <https://startupjobs.nyc/robots.txt> | `Allow: /` | 2026-12-10 |
| <https://startupjobs.nyc/browse> | 40 jobs; FAQ: 1,887 jobs at 389 startups | 2026-12-10 |
| <https://startupjobs.nyc/engineer-jobs> | 40 engineering jobs, all NYC | 2026-12-10 |
| <https://startupjobs.nyc/jobs/ramp-software-engineer-international> | JSON-LD `JobPosting`, Ashby apply link | 2026-12-10 |
| <https://startupjobs.nyc/sitemap.xml> | 392 companies, 1,887 jobs | 2026-12-10 |
