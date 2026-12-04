# Sites

Each job site this scraper reads has its own page in [`sites/`](sites/): its
status, how it's fetched, what data it gives, its options, how often it's
worth checking, its quirks, and what to edit when it changes. This page is
the index plus the rules shared by every site.

Each site is one row in the Jobs sheet's `Scrapers` tab. The row's
`criteria` cell holds that site's filters and options. Change a cell to
change behaviour; no deploy is needed.

## Status

| Site | Status | Method | Prefix | Company list | Window | Page |
|---|---|---|---|---|---|---|
| `workable` | **live** 2026-12-04 | JSON search API (undocumented) | `wk` | no | none (all pages read) | [workable.md](sites/workable.md) |
| `remoteok` | **live** 2026-12-04 | JSON API | `rok` | no | newest ~100 jobs (~4 days) | [remoteok.md](sites/remoteok.md) |
| `remotive` | **live** 2026-12-04 | JSON API, max ~4 calls/day | `rmt` | no | ~16 jobs (~1 month) | [remotive.md](sites/remotive.md) |
| `himalayas` | planned, step 2 | JSON search API | `him` | no | `max_pages` of search | [himalayas.md](sites/himalayas.md) |
| `wwr` | planned, step 2 | RSS | — | no | to check | [wwr.md](sites/wwr.md) |
| `workingnomads` | planned, step 2 | JSON API | — | no | to check | [workingnomads.md](sites/workingnomads.md) |
| `jobicy` | planned, step 2 | JSON API | — | no | to check | [jobicy.md](sites/jobicy.md) |
| `greenhouse` | planned, step 2 | JSON API per board | `gh` | yes | none (whole board) | [greenhouse.md](sites/greenhouse.md) |
| `lever` | planned, step 2 | JSON API per company | `lv` | yes | none (whole board) | [lever.md](sites/lever.md) |
| `ashby` | planned, step 2 | JSON API per board | `ab` | yes | none (whole board) | [ashby.md](sites/ashby.md) |
| `smartrecruiters` | deferred | JSON API per company, paged | `sr` | yes | none | [smartrecruiters.md](sites/smartrecruiters.md) |

Sites run by other services (Remote Rocketship in `job_scraper`, LinkedIn
and Indeed through TheirStack in `TS`) are listed in the merger repo's
`architecture/job-sites.md`, which covers all 102 sites surveyed.

Live numbers for each site (last run, counts, errors, pace) are in the
`Scrapers` tab. This page changes only when a site's status or method does.

## Shared rules

- A source adapter only turns API responses into `Job` records. Filtering,
  repeat checks and writing are done by the run loop, the same way for every
  site ([design.md](design.md)).
- `desc_sig` is filled from the description wherever the list has one, and
  left blank otherwise. No extra calls are made just for it.
- ATS (applicant tracking system: the software a company posts its jobs
  with) feeds give the company's own posting, so their apply link goes
  straight to the company's form. Job boards often link to their own page
  first.
- One site failing never stops the next; its error goes to `last_error`.

## Options every site takes (`criteria.source`)

| Key | Meaning | Default |
|---|---|---|
| `min_interval_hours` | Skip runs until this long after the site's last fetch | `0` |

Site-specific keys (`queries`, `max_pages`, `category`, …) are on each
site's page. An unknown key makes the row `bad_criteria`, so a typo is
never silently ignored.

## Check frequency (pacing)

Sites differ a lot: a busy search can gain new matching jobs every hour,
while a small board may change once a week. Each fetch therefore measures
the site and writes four columns to `_status`. The merger copies them into
the `Scrapers` tab.

| Column | Meaning |
|---|---|
| `new_per_day` | New matching jobs per day, averaged over time (the last ~3 days count most) |
| `measured_h` | Hours of runs behind that average |
| `window_h` | How far back the site's response reaches (age of its oldest job). Blank when the fetch read everything, as for a whole ATS board or Workable with no `cap hit` |
| `suggested_interval_h` | How often to check this site: 1, 2, 3, 6, 12, 24, 48, 72 or 168 hours. Blank until 24 h have been measured |

**Rule:** about one check per new matching job (`24 / new_per_day` hours),
but never longer than half of `window_h`, so no job falls off the feed
between checks. The result is rounded down to the steps above, within 1
hour to 1 week.

If the window is already shorter than the time since the last fetch,
`last_counts` says *"feed window shorter than time since last fetch: jobs
may be missed"*. That site needs checking more often.

**Using it today:** the timer starts this workflow every 6 hours, so a site
can be slowed down but not sped up.
- To check a site less often, set `min_interval_hours` in its `criteria`
  cell to the suggestion, e.g. `{"source": {"min_interval_hours": 24}}`.
- Keep a site's own limits above any suggestion: Remotive asks for at most
  ~4 calls a day.

Checking some sites hourly needs the timer to start runs more often. That
change is planned in the merger repo's `ROADMAP.md` ("Per-site pacing").

## Adding or changing a site

1. Probe the site from this machine. Save a trimmed response to
   `tests/fixtures/<site>*.json`.
2. Write `src/scrapers/sources/<site>.py` with a `fetch()` that:
   - returns `Job` records,
   - calls `result.saw(<posted time>)` for every item (this feeds
     `window_h`),
   - sets `complete=True` only when it read everything.
3. Register it in `SOURCES` in `run.py`. Add tests in `test_sources.py`.
4. Write `sites/<site>.md` with the same sections as the live pages, and
   add it to the status table above.
5. Add a row to the `Scrapers` tab (`enabled` FALSE first). Run
   `python -m scrapers run --site <site> --dry-run`, then enable it.
