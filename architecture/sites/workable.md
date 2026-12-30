# workable

| | |
|---|---|
| Status | **live** since 2026-12-04 (roadmap step 1). From 2026-12-17 runs got HTTP 429 (too many requests) at 0.5 s between pages; since 2026-12-21 requests to this host are 3 s apart and a 429 waits as `Retry-After` asks. GitHub's runners still get about 10 pages before a 429, so a run keeps the pages it read (note `rate limited after N pages`, run marked incomplete) and the next run starts at the title where it stopped |
| Code | [`src/scrapers/sources/workable.py`](../../src/scrapers/sources/workable.py) |
| Method | JSON API, undocumented, no key |
| `job_id` prefix | `wk-` + the search's job UUID |
| Company list needed | no: one search covers every Workable customer |
| Fits the goal | high: Workable's customers are mostly small and mid-size companies |

## How it's fetched

`GET https://jobs.workable.com/api/v1/jobs?query={q}&location=United%20States&workplace=remote&day_range=7`

- Answers `{totalSize, nextPageToken, jobs}`, 20 jobs a page. The next page
  is the same call plus `&pageToken={nextPageToken}`; no token means the last page.
- One paged search per query in `source.queries`. Results are sorted by
  relevance, not date, so **every page is read** (up to `max_pages`).
- `day_range=7` keeps jobs of the last 7 days (checked 2026-12-27: `full stack` went
  from 157 jobs to 27), so a title takes a page or a few instead of up to 20.
- Spellings differ: with that filter `full stack` had 27 jobs and `fullstack` none,
  so every spelling in `title_include` is searched.
- A blocked address (HTTP 429, Cloudflare error 1015) stayed blocked for over 15
  minutes, so don't retry in a loop.
- A job found by two queries is kept once.
- The first live run (2026-12-04) read 48 pages and fetched 381 jobs in about 40 s.
- Not in Workable's public docs, so it can change without notice. If it
  breaks, the per-account API below is the fallback.

## What the site gives

| Jobs column | Workable field | Notes |
|---|---|---|
| `job_id` | `id` | `wk-{uuid}` |
| `title` | `title` | |
| `job_url`, `apply_links` | `url` | `jobs.workable.com/view/…`; the company's own `apply.workable.com/{acct}/j/{shortcode}` link is **not** given; the job detail call `api/v1/jobs/{id}` has `linkoutUrl`, empty on 20 of 20 jobs checked 2026-12-06 |
| `company` | `company.title` | |
| `company_url` | `company.website` | `company.url` is Workable's own page, so it isn't used |
| `location` | `location.city`, `.subregion`, `.countryName` | city copies joined with ` / ` |
| country | `location.countryName` + `locations[]` | `TELECOMMUTE` entries ignored |
| `work_mode` | `workplace` | `remote` / `hybrid` / `on_site` |
| `posted_at` | `created` | `updated` changes on edits, so not used |
| description (flags, stack, `desc_sig`) | `description` + `requirementsSection` + `benefitsSection` | HTML |
| `salary` | none | blank |

Not used yet: `employmentType`, `company.id`. The open-job count per
company (`GET /api/v1/companies/{id}` → `totalSize`) is a size signal for
the size gate ([company-discovery.md](../company-discovery.md)).

## Options (`criteria.source`)

| Key | Meaning | Default |
|---|---|---|
| `queries` | Search terms, one paged search each | the plain phrases of `title_include` (13 today) |
| `days` | Only jobs this recent; keep it equal to `max_age_days` | `7` |
| `max_pages` | Page cap per search (20 jobs a page). Hitting it adds `cap hit: 'query'` to `last_counts` | `20` |

## Check frequency

`interval_hours` = **3** (set 2026-12-04). Every page is read, so no job can fall off between runs: no window
(`window_h` stays blank). The suggested interval comes only from how many
new matching jobs appear. The first day had 13 matches out of 381. If a
`cap hit` shows up, the fetch is no longer complete; raise `max_pages`.

## Quirks

- **City copies:** one role is listed once per office city, each with its own
  id (95 copies on the first run). Jobs with the same company, title and
  posted date become one row; the smallest id is kept so it stays the same
  from run to run. `last_counts` shows `city copies merged N`.
- **No company apply link:** the merger can match these jobs to other sites'
  copies only by company + title + date + description, never by link.
- **Many AI-training gigs:** 9 of the first 15 jobs came from Turing
  Enterprise. Add a company to `companies_exclude` to drop it.

## Fallback: per-account API (not built)

`POST https://apply.workable.com/api/v3/accounts/{account}/jobs`, body `{}`,
gives `{results, total, nextPage}` for one company. It has the shortcode
(the company apply link) but needs a company list. Unverified: how
`nextPage` is sent back, and the exact `workplace` spelling. Its ids would
use the prefix `wka-`.

## Flags

No structured clearance, citizenship or visa field; flags come from the
description text. `employmentType` (full-time, contract, …) is available
but not used yet.

## When it changes

- A field is renamed or missing: fix `parse()`, save a fresh response as
  `tests/fixtures/workable_page*.json` (trim it), and update `test_sources.py`.
- More or fewer jobs wanted: change `queries` / `max_pages` in the site's
  `criteria` cell. No deploy is needed.

## History

- 2026-12-03: switched from per-company calls to the all-company search.
- 2026-12-04: live; city copies merged.

## References

| What | Link | Checked |
|---|---|---|
| Search API docs | none found: `jobs.workable.com/api/v1/jobs` is undocumented | 2026-12-04 |
| Official per-account API (fallback) | <https://help.workable.com/hc/en-us/articles/115012771647> (`www.workable.com/api/accounts/{subdomain}?details=true`) | 2026-12-04 |

Live keys seen 2026-12-04: top level `title, totalSize, nextPageToken, jobs,
autoAppliedFilters`.
