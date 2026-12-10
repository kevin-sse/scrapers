# simplify (Simplify Jobs)

| | |
|---|---|
| Status | **live** since 2026-12-10, every 3 h; owner-approved (D42, merger `decisions.md`): public list page only, stop if blocked |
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

- **robots.txt** (`User-agent: *`, which it says covers AI crawlers too):
  `Allow: /`; disallows `/jobs/v2`, `/jobs/click/*`, `/profile`,
  `/dashboard`, `/scout/*` and similar. List pages `/l/…` and job pages
  `/p/…` are allowed. The apply redirect `/jobs/click/<id>` is disallowed.
- **Terms** (<https://simplify.jobs/terms>, updated 2026-08-19): "“Automated
  Means” means any automated or non-human method of accessing or interacting
  with the Site … including scraping, crawling, spiders, bots, robots,
  scripts, headless browsers"; prohibited: "Except through Authorized
  Automated Access, directly or indirectly use Automated Means to access,
  query, search, monitor, copy, index, cache, download, extract, collect,
  harvest …"; "The fact that information is publicly or technically
  accessible … does not constitute authorization." No public API is offered.
- **Bot protection seen:** none. All 12 requests → 200.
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
  company's ATS link can be built. That costs one request per job; skip it
  and let the merger match the job to our own Greenhouse/Lever/Ashby rows.
- `job_url` = `https://simplify.jobs/p/{id}`; posted = `start_date`
  (list) — `updated_date` moves when the job is refreshed.
- Remote/US: `location_eligibility_tokens` contains `remote:country:US`.
  Some hits list only an office (e.g. "Iowa, USA"); filter on the token.
- Window: 30 jobs ≈ 6 h at ~125/day; the first live read reached back 4.5 h, so the row runs every 3 h, 1 request.

## Risks and solutions

| Risk | Handling |
|---|---|
| Terms forbid all automated access, even of public pages | Owner decision (like D32/D34): public list page only, 1 request every 4 h, stop if blocked |
| Only 30 jobs, sorted by update, no paging | Poll every 4 h; `window_h` shows if jobs are missed; add a second curated list if needed |
| Curated list slug includes a year (`…-2026`) | A 404 fails the run visibly; read the new slug from `/latest-jobs` |
| Heavy overlap with company boards | Merger dedupes; `tracked_obj` (job page) can be used later for exact matching |
| Page JSON changes | Missing `used_fields` → `changed` status and email |

## Plan

- Adapter: **page-json** (`__NEXT_DATA__`). Effort: **S**.
- Done when: owner approves; one run reads 30 hits; only
  `remote:country:US` jobs pass; `job_id` `sim-{id}` stable across runs.

## References

| Link | What | Checked |
|---|---|---|
| <https://simplify.jobs/robots.txt> | allows `/l/`, `/p/`; disallows `/jobs/click/*` | 2026-12-10 |
| <https://simplify.jobs/terms> | Prohibited Activities: Automated Means (updated 2026-08-19) | 2026-12-10 |
| <https://simplify.jobs/l/List-Remote-Software-Engineering-Jobs-2026> | 30 jobs in page JSON, total 4396 | 2026-12-10 |
| <https://simplify.jobs/latest-jobs> | index of 134 curated lists | 2026-12-10 |
