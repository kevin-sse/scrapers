# Design

Status: draft for review, 2026-12-02 (rev 2, after architecture review).

**v1 sites:** greenhouse, lever, ashby, remoteok, remotive. Workable,
smartrecruiters and himalayas are deferred (see
`merger/architecture/decisions.md` → v1 scope).

Follows the system rules in `merger/architecture/scraper-contract.md`. This
doc covers what is specific to this scraper.

## What it does

Every 4 hours, GitHub Actions runs `python -m json_api_scraper run`. For each
enabled site in the Links `Scrapers` tab (sites listed in
[sources.md](sources.md)), it calls the site's JSON API, keeps jobs that match
the site's criteria, skips jobs already in its sheet, and appends the new ones
to today's date tab.

## Modules

```
src/json_api_scraper/
  __main__.py        CLI: run [--site X] [--dry-run], check (print resolved criteria)
  run.py             the run loop: control → seen → sites → status
  control.py         read Scrapers tab (read-only), resolve criteria, write own _status tab
  criteria.py        criteria schema (pydantic), phrase/regex matching, flags, stack
  location.py        work mode + country from structured fields or location text
  job.py             Job record → sheet row; job_id rules; URL cleanup
  sheet.py           own sheet: date tabs, header-by-name, batched read, safe append
  http.py            httpx client: timeouts, retries with backoff, per-host delay
  sources/
    base.py          Source protocol: fetch(ctx) -> Iterable[Job]
    greenhouse.py  lever.py  ashby.py  remoteok.py  remotive.py     (v1)
    workable.py  smartrecruiters.py  himalayas.py                     (later)
tests/
  fixtures/          one saved response per source
  test_<source>.py   fixture → Job fields
  test_criteria.py  test_location.py  test_job_id.py
```

`sheet.py`, `control.py`, `criteria.py` and `job.py` are the parts every
scraper will need; they're written so they can be copied as-is into the next
scraper repo (decision D10).

A source adapter only turns API responses into `Job` records. Filtering,
repeat checks and writing are the run loop's job, so every source gets the
same rules.

## Run loop

```
read Scrapers tab ─► rows where scraper == "json-api-scraper"
        │
        ├─ resolve criteria per site (bad → status bad_criteria, skip site)
        │
read own sheet: list tabs, batchGet job_id column of every date tab ─► seen
        │
for each enabled site:
   skip if min_interval_hours not reached          (status skipped)
   fetch → Job records                              (company errors → run log)
   criteria filter → matched
   drop job_id in seen → new; add to seen
   append new rows to today's tab (one call; on failure re-read ids, then retry)
   write the site's row in own _status tab
        │
exit 1 if any site error / bad_criteria
```

`--dry-run` does everything except writes, and prints the rows it would add.

## Location

Turning source data into `work_mode` and a country, used by the `countries`,
`accept_worldwide`, `accept_unknown_country` and `work_modes` criteria:

1. **Structured fields first** (Lever `workplaceType` + `country`, Ashby
   `workplaceType` + address, Workable, SmartRecruiters, Himalayas
   `locationRestrictions`).
2. **Else location text** (Greenhouse, RemoteOK, Remotive):
   - `remote` if the text has "remote", "anywhere", "work from home"; `hybrid`
     if it has "hybrid"; else `onsite` when it names a city; blank otherwise.
     Job boards that only list remote jobs set `remote`.
   - Country `US` if the text has "United States", "USA", "US", "U.S.",
     "US Only", "Americas"/"North America" (counts as US), a US state name or
     a `, XX` state code. `worldwide` for "Worldwide", "Anywhere", "Global".
     Several countries listed → all of them.
   - Nothing found → unknown.
3. Multi-location jobs (e.g. "Remote US / London") pass if any location passes.

Every location string that ends up "unknown" is counted in the run log so the
rules can be tuned against real data.

## Companies

ATS sources need company names. They live in the `_companies` tab of this
scraper's own sheet:

| Column | Holds |
|---|---|
| `ats` | `greenhouse`, `lever`, `ashby`, `workable`, `smartrecruiters` |
| `slug` | The company's name in that ATS's URLs, e.g. `stripe` |
| `company` | Display name (Lever and Ashby responses don't include one) |
| `enabled` | `TRUE` / `FALSE` |
| `added` | `seed` or `discovered`, and the date |

- The first list is entered by hand (open question 2 in
  `merger/architecture/decisions.md`). The scraper only reads this tab in v1.
- A slug that errors (404, empty response) is not a site error; it's listed
  in the run log and counted in `last_error` as `N companies failed`. The
  site is `error` only if every company failed.
- **Later:** per-company status columns, auto-disabling slugs that keep
  failing, and discovery — when a job-board row's apply link points at an
  ATS (e.g. `boards.greenhouse.io/acme/jobs/…`), add `greenhouse/acme` as
  `discovered`.

## Errors and limits

| Case | What happens |
|---|---|
| Network error, 5xx, 429 | Retry 3× with exponential backoff (1 s, 2 s, 4 s + jitter); then fail that request |
| One company's board fails | Logged in `_companies`; site continues |
| Whole site fails (job board down, every company failed) | Site `status = error`; next site runs |
| Links sheet unreadable | Run stops, exit 1 (no criteria) |
| Own sheet append fails or times out | Re-read the tab's `job_id` column (a timed-out append may have gone through), retry only the missing ids. Still failing → site `status = error`; the next run rebuilds `seen` from the sheet, so the rows are written then and never twice |
| Sheets `429` | Backoff as Google advises; a run makes ~5 + 2 × sites requests, well under 60/min |

Politeness: one request at a time per host, at least 0.5 s apart; ATS
companies fetched with up to 4 hosts in parallel at most. User-Agent names the
tool, no personal details.

## GitHub Actions

`.github/workflows/scrape.yml`:

- `on: schedule: cron "17 */4 * * *"` and `workflow_dispatch` (with an optional
  `site` input for running one site).
- `concurrency: group: scrape, cancel-in-progress: false`.
- `ubuntu-latest`, Python 3.12, `pip install -r requirements.txt`.
- Secrets: `GOOGLE_CREDS_JSON`, `SHEET_ID`, `LINKS_SPREADSHEET_ID`. The
  service account is Viewer on the Links sheet, Editor on its own sheet.
- `timeout-minutes: 20`.

No Playwright in this repo, so runs are fast and cheap.

## Testing

- Each source has a saved response in `tests/fixtures/` and a test that checks
  the Job fields it produces (ids, URLs, dates, work mode, country).
- Criteria, location and `job_id` rules have table tests.
- The sheet layer is tested against a fake in-memory sheet; one manual
  `--dry-run` against the real sheets before turning on the schedule.
- Lint/types: `ruff check`, `ruff format --check`, `mypy --strict src`.
