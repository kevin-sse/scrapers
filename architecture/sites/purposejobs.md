# purposejobs (Purpose Jobs)

| | |
|---|---|
| Status | researched 2026-12-10 — **YES**: Getro board; a filter URL gives the 20 newest remote software jobs in the page |
| Method | plain HTTP; Getro page data (`__NEXT_DATA__`) on a filter URL |
| `job_id` | `pj-` + Getro job `id` |
| Company list needed | no |

## What the site is

Purpose Jobs ("discover startup & tech roles that align with your values")
is a Midwest-rooted startup job site run by Repurpose Group LLC. Its job
board at `/discover` is a **Getro** "ecosystem" board (`previewUrl:
purpose.getro.com`); the rest of the site is HubSpot CMS. On 2026-12-10:
**9,274 jobs**; job function "Software Engineering" → **1,515**; plus work
mode remote → **379**. Most `url`s go straight to the ATS (Greenhouse,
Ashby, Lever, Workday); some go to LinkedIn or Wellfound. Companies range
from GitLab and Wells Fargo to small startups (`organization.headCount`,
`stage` given).

## Access

- **robots.txt**: `User-agent: *`; disallows only HubSpot preview paths
  (`/_hcms/preview/`, `/hs/manage-preferences/`, `/*?*hs_preview=*` …).
  `/discover/jobs` is allowed.
- **Terms** (<https://www.purpose.jobs/legal>, "Terms of service"): no
  clause on scraping or automated reading. The only bot rule is about
  accounts: "You must be a human. Accounts registered by “bots” or other
  automated methods are not permitted." We register nothing. Getro's own
  platform terms were not checked.
- **Bot protection:** none; 5 requests → 200. No login.
- Getro's internal search API is not used (ruled out earlier). Only the
  public page is read.

## How it would be fetched

```
GET https://www.purpose.jobs/discover/jobs?filter=eyJqb2JfZnVuY3Rpb25zIjpbIlNvZnR3YXJlIEVuZ2luZWVyaW5nIl0sIndvcmtfbW9kZSI6WyJyZW1vdGUiXX0=
```

- `filter` is base64 of
  `{"job_functions":["Software Engineering"],"work_mode":["remote"]}`. The
  server applies it before rendering (`jobs.total` 9,274 → 1,515 → 379), so
  the 20 jobs in the page are all remote software roles, newest first.
- Jobs: `props.pageProps.initialState.jobs.found` (20), `jobs.total`.
  No paging without the internal API.
- Fields: `id, title, url` (ATS apply link), `createdAt` (Unix s),
  `workMode, locations, searchableLocations, locationDetails, source`
  (`career_page`), `skills, compensationAmountMinCents,
  compensationAmountMaxCents, compensationPublic, featured`,
  `organization {id, name, slug, stage, headCount, industryTags, topics}`.
- `job_url` = `url` (the ATS posting); Getro page
  `https://www.purpose.jobs/discover/companies/{organization.slug}/jobs/{id}-…`
  is not needed.
- Remote/US: all results have `workMode: "remote"`; keep those whose
  `locations` include `United States` or are only `Remote`, and drop ones
  naming another country. Title filter still applies ("Talent Acquisition
  Partner" slipped in under the function).
- Window: the 20 jobs spanned 2026-12-08 17:33 → 2026-12-10 12:10 UTC,
  **~42 h**, so **~11 new matching jobs a day** (some duplicates, e.g. 4
  GitLab "Intermediate Backend Engineer" postings).

## Risks and solutions

| Risk | Handling |
|---|---|
| Only 20 jobs per page, no paging | 42 h window → run every 12 h; `window_h` warns if it shrinks. Add a second filter (e.g. `"job_functions":["Data Science"]`) if needed |
| Getro `filter` keys are undocumented | Check `jobs.total`: a jump to ~9,000 means the filter was ignored → `changed` |
| Big companies (GitLab, Wells Fargo) overlap our ATS rows | Merger dedupes on ATS URL |
| Same `__NEXT_DATA__` shape as other Getro boards | One shared Getro page-json adapter (also `midweststartups`) |

## Plan

- Adapter: **page-json** (Getro `__NEXT_DATA__`), one request, every 12 h.
  Effort: **S**.
- Also a discovery source: `url` gives Greenhouse/Lever/Ashby board names and
  `organization.headCount` a size signal.
- Done when: one run reads 20 jobs; `total` stays in the hundreds; only
  US-eligible remote jobs pass; `job_id` `pj-{id}` stable.

Fixture: `tests/fixtures/purposejobs.html` — `__NEXT_DATA__` trimmed to 5
jobs from the filter URL above.

## References

| Link | What | Checked |
|---|---|---|
| <https://www.purpose.jobs/robots.txt> | only HubSpot preview paths disallowed | 2026-12-10 |
| <https://www.purpose.jobs/legal> | Terms of service: bots may not register accounts; no scraping clause | 2026-12-10 |
| <https://www.purpose.jobs/discover/jobs> | Getro board, `jobs.total` 9,274 | 2026-12-10 |
| filter URL above | remote software engineering, `total` 379, 20 in page | 2026-12-10 |
