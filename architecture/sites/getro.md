# getro (Getro-hosted VC portfolio job boards)

| | |
|---|---|
| Status | **live** on GitHub since 2026-12-27 (`src/scrapers/sources/getro.py`), one site per board. The boards refused plain requests (403) around 2026-12-23, so they were in the browser extension until then; its reader is in the git history (before extension 0.19) if they refuse again |
| Method | plain HTTP; a filtered `/jobs` page embeds 20 jobs as JSON (`__NEXT_DATA__` → `props.pageProps.initialState.jobs.found`) |
| `job_id` | `getro-` + the job's `id` (integer, shared across all Getro boards) |
| Company list needed | no; board hosts are adapter options |
| Boards | `accel`, `generalcatalyst`, `insightpartners`, `khosla`, `lererhippeau`, `purposejobs`; LLR Partners is not built |

## What the site is

Getro is a SaaS that runs job boards for VC firms. Each board lists jobs
that Getro collects from its portfolio companies' career pages and ATS
boards. All boards share one page format and one filter vocabulary, so one
adapter with the board host as an option covers them all.

## Per-board results

Filter used: `?job_functions=Software%20Engineering&searchable_locations=Remote`
(newest first; every embedded job had `workMode: "remote"`).

| Board | Host | Remote SWE total | Jobs embedded | Reaches back to | Interval |
|---|---|---|---|---|---|
| Accel | jobs.accel.com | 580 | 20 | 2026-12-08 18:23 (~42 h) | 6 h |
| General Catalyst | jobs.generalcatalyst.com | 352 | 20 | 2026-12-08 14:34 (~46 h) | 6 h |
| Insight Partners | jobs.insightpartners.com | 260 | 20 | 2026-12-04 12:25 (~6 days) | 24 h |
| Khosla Ventures | jobs.khoslaventures.com | 136 | 20 | 2026-11-24 11:24 (~16 days) | 24 h |
| Lerer Hippeau | jobs.lererhippeau.com (`/` redirects to `/jobs`) | 51 | 20 | 2026-11-06 (~34 days) | 24 h |
| LLR Partners | portfoliojobs.llrpartners.com | 7 | 7 (all) | 2026-08-20 | 24 h |

Unfiltered `/jobs` totals: GC 20,413; Insight 10,658; Khosla 5,602;
Lerer 2,073; LLR 788. Accel's unfiltered `/jobs` embedded **0** jobs
(`total: 0`), but its filtered URL embedded 20 as normal; always fetch a
filtered URL.

## Access

- **Login:** not needed.
- **Search API:** not called. The page reads filters
  straight from the URL and renders them server-side, so no API is needed.

## How it would be fetched

```
GET https://{board_host}/jobs?job_functions=Software%20Engineering&searchable_locations=Remote
```

- One request per board. Results come newest first (`createdAt`
  descending); no sort parameter is needed.
- Filter parameters accepted in the URL (from the board's own script):
  `q, page, filter, job_functions, searchable_locations,
  searchable_location_option, organization.stage,
  organization.head_count, organization.industry_tags, seniority,
  compensation_*`. Verified: `job_functions=Software Engineering`
  (GC: 20,413 → 2,532 with `searchable_locations=United States`) and
  `searchable_locations=Remote` (Khosla 136, all `workMode: remote`).
  `searchable_location_option=remote_only` returned 0 jobs (wrong value; not
  needed).
- `Remote` and `United States` can't be required together in one URL as far
  as tested; use `Remote` and keep US jobs in code (`locations` contains
  "United States", a "…, USA" place, or only "Remote").
- Fields per job: `id, slug, title, url` (the company's ATS/career link,
  e.g. Ashby or Greenhouse), `createdAt` (Unix seconds), `locations,
  searchableLocations, locationDetails, workMode` (`remote`/`hybrid`/
  `on_site`), `seniority, skills, source`, compensation
  (`compensationAmountMinCents/MaxCents, Currency, Period, Public`),
  `organization {id, name, slug, stage` (e.g. `series_a`), `headCount,
  industryTags, topics}`.
- `job_url` = `https://{board_host}/companies/{organization.slug}/jobs/{slug}`
  (links of this shape are in the page) or the ATS `url` directly.
- `job_function=Software Engineering` is loose: GC's first page included
  "Strategic Account Executive" at Stripe. Apply the usual title filter.
- Many jobs appear on several boards (same Getro `id`, e.g. 6sense on Accel
  and Insight). Dedupe on `id` inside the adapter.

**Checked 2026-12-27:**
- Clicking filters on a board writes `?filter=<base64 of JSON>`, e.g.
  `{"job_functions":["Software Engineering"],"searchable_location_option":["remote"],"searchable_locations":["United States"]}`.
  The server applies it (Accel: 366 jobs, all remote and US; the built-in search has
  558). The same names as plain parameters give the same jobs, so remote **and** US
  can be asked for: `searchable_location_option=remote&searchable_locations=United%20States`.
- `page=2` still returns page 1. `q=` works, but ranks by match, not date.
- All six boards answered a plain request from a home address with 200 again.
  GitHub's runners got 200 with jobs too.
- Now and then a page comes with `total: 0` and no jobs. That answer is cached for
  60 s, so the reader waits 65 s and asks again, twice at most. A board that stays
  empty is an `error`, never "0 jobs".

**What a run asks for:** two searches per board, remote + United States and remote
anywhere (some jobs only say "Remote"). `source.url` in the criteria cell, copied from
the board with your filters, replaces both.

## Risks and solutions

| Risk | Handling |
|---|---|
| Only 20 jobs; Accel/GC fill that in under 2 days | 6 h polling on those two; `window_h` shows gaps |
| Job function tag is noisy | Title filter in code |
| Non-US remote jobs mixed in | Keep only US or location-free remote jobs |
| Accel unfiltered page embeds no jobs | Always use the filtered URL; 0 jobs on a filtered page → `changed` status |
| Page JSON changes | Missing `used_fields` → `changed` status and email |

## Plan

- Adapter: **page-json** (`__NEXT_DATA__`), one adapter, option
  `boards: [host, …]`. Effort: **S**.
- Done when: one run reads 20 jobs per board (7 for LLR);
  only US-eligible remote SWE titles pass; `job_id` stable across runs and
  boards.
- Fixture: `tests/fixtures/getro.html` — from
  `https://jobs.khoslaventures.com/jobs?job_functions=Software%20Engineering&searchable_locations=Remote`
  (fetched 2026-12-10), trimmed to 5 jobs and a few `network` fields.

## References

| Link | What | Checked |
|---|---|---|
| `cdn.getro.com/.../pages/_app-*.js` | list of URL filter parameters | 2026-12-10 |
