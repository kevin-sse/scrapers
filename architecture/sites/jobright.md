# jobright (Jobright.ai)

| | |
|---|---|
| Status | **live** since 2026-12-10, every hour |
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
  and Crunchbase URLs, `companyURL` → `company_url`.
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
| Only 20 jobs, ~3 h window, no paging found | Poll every 1–3 h; `window_h` shows missed jobs |
| TLS resets (3 of 11) | Shared HTTP retries cover flakes; a steady fail means the site stopped answering |
| No company apply link without login | `job_url` = Jobright page; merger adds company link from other sites |
| Overlap with company boards | Merger dedupes |

## Plan

- Adapter: **page-json**. Effort: **S**.
- Done 2026-12-10: first live dry run read 20 jobs, 9
  matched `_default`, window 3 h. `publishTime` is UTC (a job shown as
  "4 minutes ago" had a UTC time 4 minutes before the probe).

## References

| Link | What | Checked |
|---|---|---|
| <https://jobright.ai/remote-jobs> | 20 jobs in page JSON, US-remote SWE default | 2026-12-10 |
| <https://jobright.ai/sitemap.xml> | index incl. `sitemap-remote-jobs.xml` (fetch reset) | 2026-12-10 |

## Recorded searches

`?jobTitle=data+engineer` in the address gives the 20 newest jobs for that title
(checked 2026-12-27), so `source.url` can hold one address per title.
