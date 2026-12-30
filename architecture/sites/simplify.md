# simplify (Simplify Jobs)

| | |
|---|---|
| Status | **live** since 2026-12-10, every 3 h |
| Method | plain HTTP; a curated list page embeds 30 jobs as JSON (`__NEXT_DATA__` → `props.pageProps.initialJobHits`) |
| `job_id` | `sim-` + the job's `id` (UUID) |
| Company list needed | no |

## What the site is

A job aggregator and auto-apply tool that tracks ATS postings (each job has a
`tracked_obj` such as `ashbyhq:<company>/<uuid>`). Its curated list "The Best
Remote Software Engineering Jobs in 2026" (US-based remote SWE) reported
`total: 4396`, `addedThisWeek: 882` (about 125 a day). Most jobs come from
Greenhouse, Lever, Ashby and Workday boards; the value is companies we don't
list on our boards, plus clean seniority and salary fields.

## Access

- **Login:** not needed for list or job pages.
- **Search:** `/jobs` renders client-side (no jobs in the HTML) from a hosted
  search index (hits carry `objectID`); that needs a key embedded in the
  site's code. Not called, not to be used.

## How it would be fetched

```
GET https://simplify.jobs/l/List-Remote-Software-Engineering-Jobs-2026
```

- One page, 30 newest jobs (by `updated_date`). **No paging:** `?page=2`
  returned the same 30. Other curated lists (`/latest-jobs` lists 134, e.g.
  `Senior-Software-Jobs-at-Unicorn-Startups`) could add a few more.
- Fields per hit: `id, title, company_name, company_id, company_size,
  experience_level, functions, locations, location_eligibility_tokens`
  (e.g. `remote:country:US`), `travel_requirements` ("Remote"),
  `min_salary, max_salary, salary_period, currency_type, funding_stage,
  year_founded, updated_date, start_date` (Unix seconds).
- Job page `https://simplify.jobs/p/{id}` has JSON-LD `JobPosting`
  (`datePosted`, `hiringOrganization.sameAs`) and `__NEXT_DATA__` →
  `jobPosting.tracked_obj` (`ashbyhq:leantechniques/<uuid>`), from which the
  company's ATS link can be built. The scraper opens
  this page only for `company_url`: once per company with a new job, at most
  20 a run. ATS links are left to the merger, which matches the job to our own
  Greenhouse/Lever/Ashby rows.
- `job_url` = `https://simplify.jobs/p/{id}`; posted = `start_date`
  (list) — `updated_date` moves when the job is refreshed.
- Remote/US: `location_eligibility_tokens` contains `remote:country:US`.
  Some hits list only an office (e.g. "Iowa, USA"); filter on the token.
- Window: 30 jobs ≈ 6 h at ~125/day; the first live read reached back 4.5 h, so the row runs every 3 h, 1 request.

## Risks and solutions

| Risk | Handling |
|---|---|
| Only 30 jobs, sorted by update, no paging | Poll every 4 h; `window_h` shows if jobs are missed; add a second curated list if needed |
| Curated list slug includes a year (`…-2026`) | A 404 fails the run visibly; read the new slug from `/latest-jobs` |
| Heavy overlap with company boards | Merger dedupes; `tracked_obj` (job page) can be used later for exact matching |
| Page JSON changes | Missing `used_fields` → `changed` status and email |

## Plan

- Adapter: **page-json** (`__NEXT_DATA__`). Effort: **S**.
- Done when: one run reads 30 hits; only
  `remote:country:US` jobs pass; `job_id` `sim-{id}` stable across runs.

## References

| Link | What | Checked |
|---|---|---|
| <https://simplify.jobs/l/List-Remote-Software-Engineering-Jobs-2026> | 30 jobs in page JSON, total 4396 | 2026-12-10 |
| <https://simplify.jobs/latest-jobs> | index of 134 curated lists | 2026-12-10 |
