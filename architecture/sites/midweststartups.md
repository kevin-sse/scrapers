# midweststartups (Midwest Startups job board)

| | |
|---|---|
| Status | researched 2026-12-10 — **DISCOVERY**: Getro board, only ~14 remote software jobs in total |
| Method | plain HTTP; Getro page data (`__NEXT_DATA__`), first 20 jobs per filter URL |
| Company list needed | no |

## What the site is

A **Getro** "ecosystem" board for Midwest startups (`kind: ecosystem`). The
bare domain redirects to `/talent-network`; jobs are at `/jobs`. On
2026-12-10: **377 jobs** in total, **14** with job function "Software
Engineering" and work mode remote. Those 14 came from 5 companies: Branch
(Greenhouse `branch`), Loop Returns (Lever `loopreturns`), Current Mobile
(Greenhouse `modemobile`), Tesouro (Gusto), Kin Insurance (Ashby `kin`). The
newest was posted 2026-12-09, the oldest in 2024.

## Access

- **robots.txt**: `User-agent: *`, `Allow: /`, `Crawl-delay: 1`.
- **Terms:** the board's own `network.legal` block is empty and the footer
  links only a privacy policy (Getro's). No clause on automated access found.
  Getro's own terms were not checked.
- **Bot protection:** none; 4 requests → 200. No login.
- Getro's internal search API is not used (ruled out earlier).

## How it would be fetched

```
GET https://jobs.midweststartups.com/jobs?filter=eyJqb2JfZnVuY3Rpb25zIjpbIlNvZnR3YXJlIEVuZ2luZWVyaW5nIl0sIndvcmtfbW9kZSI6WyJyZW1vdGUiXX0=
```

- `filter` is base64 of `{"job_functions":["Software Engineering"],"work_mode":["remote"]}`.
  The server applies it before rendering: `jobs.total` fell from 377 to 14.
- Jobs: `props.pageProps.initialState.jobs.found` (first 20), `jobs.total`.
- Fields: `id, title, url` (the ATS posting), `createdAt` (Unix s),
  `workMode, locations, searchableLocations, locationDetails, source,
  skills, compensationAmountMin/MaxCents, compensationPublic, featured`,
  `organization {id, name, slug, stage, headCount, industryTags, logoUrl}`.
- Remote/US: `workMode == "remote"` plus `locations` containing
  `United States` or only `Remote`.

## Risks and solutions

| Risk | Handling |
|---|---|
| ~0.5 matching jobs a day | Not worth a scheduled row. Use for discovery: the 5 companies above, and later a broader read of `organization` names |
| Getro `filter` keys are undocumented | One fixture; a run that ignores the filter shows `total` jump to ~377 |

## Plan

- No job scraper. Discovery: read the filtered page once a month and add new
  Greenhouse/Lever/Ashby boards from `url`. Effort: **S** (shares a Getro
  page-json adapter with `purposejobs`).

Fixture: `tests/fixtures/midweststartups.html` — `__NEXT_DATA__` trimmed to 5
jobs from the filter URL above.

## References

| Link | What | Checked |
|---|---|---|
| <https://jobs.midweststartups.com/robots.txt> | `Allow: /`, `Crawl-delay: 1` | 2026-12-10 |
| <https://jobs.midweststartups.com/jobs> | Getro board, `jobs.total` 377 | 2026-12-10 |
| filter URL above | remote software engineering, `total` 14 | 2026-12-10 |
