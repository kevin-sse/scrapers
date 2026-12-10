# jobright (Jobright.ai)

| | |
|---|---|
| Status | **live** since 2026-12-10, every hour; owner-approved (D41, merger `decisions.md`): public page only, stop if blocked |
| Method | plain HTTP; `/remote-jobs` embeds 20 jobs as JSON (`__NEXT_DATA__` → `props.pageProps.defaultData[].jobResult`) |
| `job_id` | `jr-` + `jobId` (24-hex id) |
| Company list needed | no |

## What the site is

An AI job-matching site with a large aggregated job index (US-focused,
strong on H1B and work-authorization fields). `/remote-jobs` defaults to
US-remote software engineering (`workModel: [2]`, `city: "Within US"`,
`domain: software_engineering`). The 20 jobs on the page were all posted in
the last ~3 hours, so volume is high. Jobs come from company sites and ATS
boards (`isCompanySiteLink: true`), overlapping our Greenhouse/Lever/Ashby
reads. Unique value: wide company coverage, plus `isClearanceRequired`,
`isCitizenOnly`, `isWorkAuthRequired` flags on the job page.

## Access

- **robots.txt** (`*`): `Allow: /remote-jobs`, `Allow: /remote-jobs/*`,
  `Allow: /jobs/*`; disallows `/api/`, `/legal`, `/jobs/recommend`,
  `/matching`. `ClaudeBot` and `GPTBot` are disallowed `/jobs/` (named AI
  crawlers only; our scraper is not one).
- **Terms:** not found. `/terms`, `/terms-of-service`, `/legal/terms`,
  `/legal/terms-of-use` → 404; `/legal` is robots-disallowed and no link to
  terms is in the page HTML; web search found none. Assume they forbid
  automated access, as most job aggregators do: **the owner should read the
  terms in a browser before approving.**
- **Bot protection seen:** no challenge. 11 requests: 8 → 200, 3 failed with a
  TLS connection reset (`SSL_ERROR_SYSCALL`), including `/remote-jobs` once
  and the remote-jobs sitemap. Could be flaky or a connection-level limit.
- **Login:** list and job pages are public (`logined: false`). The company's
  apply link is **not** in the anonymous data: `url` and `applyLink` both
  point to `https://jobright.ai/jobs/info/{jobId}`.

## How it would be fetched

```
GET https://jobright.ai/remote-jobs
```

- 20 jobs, newest first. Paging not found (no page links in HTML); not
  tested further to stay within the probe budget.
- Fields (`jobResult`): `jobId, jobTitle, jobSeniority, jobLocation,
  jobLocations, jobLocationWorkModels, isRemote, workModel, publishTime`
  (`2026-12-10 13:44:22`, UTC assumed), `salaryDesc` ("$99K/yr - $196K/yr"),
  `employmentType, jobSummary, minYearsOfExperience, applicantsCount`;
  `companyResult`: `companyName, companySize, companyCategories`, LinkedIn
  and Crunchbase URLs.
- Job page `/jobs/info/{jobId}` has JSON-LD `JobPosting` (`datePosted`,
  `hiringOrganization.sameAs` = company site, `applicantLocationRequirements`)
  and the flags above. One request per job; skip in the first version.
- `job_url` = `https://jobright.ai/jobs/info/{jobId}`; company link from the
  merger.
- Window: 20 jobs ≈ 3 h. Interval: hourly would be needed for full coverage;
  every 3 h gets most of it.

## Risks and solutions

| Risk | Handling |
|---|---|
| Terms unknown, likely forbid scraping | Owner reads them; if forbidden, decide as D32 (public page only, stop if blocked) |
| Only 20 jobs, ~3 h window, no paging found | Poll every 1–3 h; `window_h` shows missed jobs |
| TLS resets (3 of 11) | Shared HTTP retries cover flakes; a steady fail means blocked → stop (D36) |
| No company apply link without login | `job_url` = Jobright page; merger adds company link from other sites |
| Overlap with company boards | Merger dedupes |

## Plan

- Adapter: **page-json**. Effort: **S**.
- Done 2026-12-10: approved as D41; first live dry run read 20 jobs, 9
  matched `_default`, window 3 h. `publishTime` is UTC (a job shown as
  "4 minutes ago" had a UTC time 4 minutes before the probe).

## References

| Link | What | Checked |
|---|---|---|
| <https://jobright.ai/robots.txt> | allows `/remote-jobs`, `/jobs/*` | 2026-12-10 |
| <https://jobright.ai/remote-jobs> | 20 jobs in page JSON, US-remote SWE default | 2026-12-10 |
| <https://jobright.ai/sitemap.xml> | index incl. `sitemap-remote-jobs.xml` (fetch reset) | 2026-12-10 |
| terms | not found (four URLs 404, `/legal` robots-disallowed) | 2026-12-10 |
