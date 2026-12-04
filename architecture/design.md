# Design

Status: draft for review, 2026-12-02 (rev 2, after architecture review).

**Build order:** workable (all-company search) first; then remoteok,
remotive; then greenhouse, lever, ashby once company discovery is in place
([company-discovery.md](company-discovery.md)). Smartrecruiters and himalayas
are deferred (see
`merger/architecture/decisions.md` → v1 scope).

Follows the system rules in `merger/architecture/scraper-contract.md`. This
doc covers what is specific to this scraper.

## What it does

Every 6 hours the Apps Script timer starts the workflow, which runs `python -m scrapers run`. For each
enabled site in the Jobs `Scrapers` tab (sites listed in
[sources.md](sources.md)), it calls the site's JSON API, keeps jobs that match
the site's criteria, skips jobs already in its sheet, and appends the new ones
to today's date tab.

## Modules

```
src/scrapers/
  __main__.py        CLI: run [--site X] [--dry-run], check (print resolved criteria)
  run.py             the run loop: control → seen → sites → status
  own_sheet.py       own sheet: date tabs, seen ids, safe append
  pacing.py          per-site pace numbers (sources.md, "Check frequency")
  http.py            httpx client: timeouts, retries with backoff, per-host spacing
  core/              shared with the merger (copied by scripts/sync_core.sh)
    control.py       read the Scrapers tab (read-only)
    criteria.py      criteria schema (pydantic), phrase/regex matching, flags, search terms
    location.py      work mode + country from location text
    job.py           Job record → sheet row
    ids.py urls.py   job_id rules; URL cleanup, job-specific test, ATS keys
    cells.py         HYPERLINK and text cells for USER_ENTERED writes
    desc_sig.py      description SimHash
    sheets.py        Sheets API client with retries; fake_sheets.py for tests
    table.py         header-by-name, A1 ranges
    settings.py      env / .env settings
  sources/
    base.py          Source protocol: fetch(http, options) -> FetchResult
    workable.py  remoteok.py  remotive.py                     (roadmap step 1)
    wwr.py  workingnomads.py  jobicy.py  himalayas.py
    greenhouse.py  lever.py  ashby.py                         (step 2)
tests/
  fixtures/          saved API responses (trimmed)
  test_sources.py    fixture → Job fields
  test_criteria.py  test_core_basics.py  test_run.py (fake sheet)
```

`core/` is shared with the merger: `scripts/sync_core.sh` copies it into
`merger/src/merger/core/` (decision D10). Edit it here, then sync.

A source adapter only turns API responses into `Job` records. Filtering,
repeat checks and writing are the run loop's job, so every source gets the
same rules.

## Run loop

```
read Scrapers tab ─► rows where scraper == "scrapers"
        │
        ├─ resolve criteria per site (bad → status bad_criteria, skip site)
        │
read own sheet: list tabs, batchGet job_id column of every date tab ─► seen
        │
for each enabled site:
   skip if not due (interval_hours column)         (status kept, next_run_at refreshed; --site/--force override)
   fetch → Job records                              (company errors → run log)
   criteria filter → matched
   drop job_id in seen → new; add to seen
   append new rows to today's tab (one call; on failure re-read ids, then retry)
   compare the response's fields with the adapter's lists (missing → status changed)
   write the site's status cells in its Jobs Scrapers row (incl. pace columns)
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

Greenhouse, Lever and Ashby need a list of companies to poll; none of them
publishes one. How the list is built, checked and split into polling tiers
(`hot` every run, `warm` daily, `cold` weekly) is in
[company-discovery.md](company-discovery.md). The scraper reads the
`_companies` tab each run, polls the companies due by tier, and updates each
polled company's state in `_company_state`.

A company whose board fails is not a site error. Only a `404` counts toward
`fails`; an empty board (`200`, zero jobs) is just quiet, and timeouts / `429`
are retried next time. Failures are listed in the run log. The site is
`error` only if every polled company failed.

## Errors and limits

| Case | What happens |
|---|---|
| Network error, 5xx, 429 | Retry 3× with exponential backoff (1 s, 2 s, 4 s + jitter); then fail that request |
| One company's board fails | Logged in `_companies`; site continues |
| Whole site fails (job board down, every company failed) | Site `status = error`; next site runs |
| Jobs sheet unreadable | Run stops, exit 1 (no criteria) |
| Own sheet append fails or times out | Re-read the tab's `job_id` column (a timed-out append may have gone through), retry only the missing ids. Still failing → site `status = error`; the next run rebuilds `seen` from the sheet, so the rows are written then and never twice |
| Sheets `429` | Backoff as Google advises; a run makes ~5 + 2 × sites requests, well under 60/min |

Politeness: one request at a time per host, at least 0.5 s apart; ATS
companies fetched with up to 4 hosts in parallel at most. User-Agent names the
tool, no personal details.

## GitHub Actions

`.github/workflows/scrape.yml`:

- `on: workflow_dispatch` (inputs: `site` to run one site now, `force` to
  run every site now), started by the Apps Script timer whenever one of the
  sites is due (merger repo, `architecture/trigger.md`). No `schedule`
  trigger.
- `concurrency: group: scrape, cancel-in-progress: false`.
- `ubuntu-latest`, Python 3.12, `pip install -r requirements.txt`.
- Secrets: `GOOGLE_CREDS_JSON`, `SHEET_ID`, `JOBS_SPREADSHEET_ID`. The
  account is the shared one (merger repo, D25); the code opens Jobs only to
  read the `Scrapers` tab.
- `timeout-minutes: 30` (a warning is logged past 20 minutes).

No Playwright in this repo, so runs are fast and cheap.

## Testing

- Each source has a saved response in `tests/fixtures/` and a test that checks
  the Job fields it produces (ids, URLs, dates, work mode, country).
- Criteria, location and `job_id` rules have table tests.
- The sheet layer is tested against a fake in-memory sheet; one manual
  `--dry-run` against the real sheets before turning on the schedule.
- Lint/types: `ruff check`, `ruff format --check`, `mypy --strict src`.
