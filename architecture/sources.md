# Sites

Which sites we chose and why: [sites.md](sites.md).

Each job site this scraper reads has its own page in [`sites/`](sites/): its
status, how it's fetched, what data it gives, its options, how often it's
worth checking, its quirks, and what to edit when it changes. This page is
the index plus the rules shared by every site. The step 2 sites are designed
in [step2-sites.md](step2-sites.md): what each supports, how it is read, its
risks and how they are handled.

Each site is one row in the Jobs sheet's `Scrapers` tab. Its
`interval_hours` cell sets how often it is fetched, and its `criteria` cell
holds its filters and options. Change a cell to change behaviour; no deploy
is needed.

## Status

| Site | Status | Method | Prefix | Company list | Window | Page |
|---|---|---|---|---|---|---|
| `workable` | **live** 2026-12-04, every 3 h | JSON search API (undocumented) | `wk` | no | none (all pages read) | [workable.md](sites/workable.md) |
| `remoteok` | **live** 2026-12-04, every 24 h | JSON API | `rok` | no | newest ~100 jobs (~4 days) | [remoteok.md](sites/remoteok.md) |
| `remotive` | **live** 2026-12-04, every 168 h | JSON API, max ~4 calls/day | `rmt` | no | ~16 jobs (~1 month) | [remotive.md](sites/remotive.md) |
| `himalayas` | **live** 2026-12-07, every 6 h | JSON search API | `him` | no | 3 pages per search phrase | [himalayas.md](sites/himalayas.md) |
| `jobicy` | **live** 2026-12-07, every 6 h | JSON feed API, cursor | `jcy` | no | none (whole 7-day feed read) | [jobicy.md](sites/jobicy.md) |
| `workingnomads` | **live** 2026-12-07, every 12 h | JSON list; link-out redirect gives the company page | `wn` | no | newest ~38 jobs | [workingnomads.md](sites/workingnomads.md) |
| `wwr` | **live** 2026-12-07, every 24 h | RSS, 3 category feeds | `wwr` | no | the feeds' items | [wwr.md](sites/wwr.md) |
| `greenhouse` | **live** 2026-12-07, every 12 h | JSON API per board | `gh` | yes (`_companies`, company-discovery.md) | none (whole board) | [greenhouse.md](sites/greenhouse.md) |
| `lever` | **live** 2026-12-07, every 12 h | JSON API per company | `lv` | yes | none (whole board) | [lever.md](sites/lever.md) |
| `ashby` | **live** 2026-12-07, every 12 h | JSON API per board | `ab` | yes | none (whole board) | [ashby.md](sites/ashby.md) |
| `remoterocketship` | **live** through the [Chrome extension](../extension/) since 2026-12-23, every 3 h | page data (`__NEXT_DATA__`) | `rr` | no | `max_pages` | [remoterocketship.md](sites/remoterocketship.md) |
| `builtin` | **live** 2026-12-07, every 12 h | HTML job cards | `bi` | no | 3 pages | [builtin.md](sites/builtin.md) |
| `adzuna` | built 2026-12-07, **waiting for its free key**; then every 12 h | JSON search API with a key (GitHub secrets) | `adz` | no | 2 pages per search phrase | [adzuna.md](sites/adzuna.md) |
| `hn` | live 2026-12-10, every 12 h | Algolia HN Search API, no key; this and last month's "Who is hiring?" threads | `hn` | no | whole threads | [hn.md](sites/hn.md) |
| `jobgether` | live 2026-12-10, refused us 2026-12-15 to 24, live again, every 6 h | documented public JSON API, POST, no key; `united-states` + full remote, newest first | `jg` | no | 2 pages of 25 per title phrase | [jobgether.md](sites/jobgether.md) |
| `jobright` | live 2026-12-10, every hour | page data (`__NEXT_DATA__`) on `/remote-jobs`: 20 newest US-remote software jobs | `jr` | no | one page | [jobright.md](sites/jobright.md) |
| `simplify` | live 2026-12-10, every 3 h | page data (`__NEXT_DATA__`) on one curated US-remote software list: 30 most recently updated jobs | `sim` | no | one page | [simplify.md](sites/simplify.md) |
| `venturefizz` | built 2026-12-10, **row off: blocked** | WordPress REST API `/wp-json/wp/v2/job_listing`, remote type + software/IT categories | `vf` | no | one page of 100 | [venturefizz.md](sites/venturefizz.md) |
| `fourdayweek` | live 2026-12-10, every 24 h | documented public JSON API, no key; engineering + remote + United States, 100 newest (~7 days) | `4dw` | no | one page | [fourdayweek.md](sites/fourdayweek.md) |
| `remotefirstjobs` | live 2026-12-10, every 4 h | RSS (100 newest, ~10 h), then the JobPosting data on each job page whose title matches, for the allowed countries; row sets `accept_unknown_country: false` | `rfj` | no | one feed | [remotefirstjobs.md](sites/remotefirstjobs.md) |
| `a16z` | live 2026-12-10, every 24 h | Next.js page data (`sources/nextflight.py`) on the filtered jobs page: software engineer, US, remote, newest; echoed filters are checked | `a16z` | no | one page of 25 (~16 days) | [a16z.md](sites/a16z.md) |
| `greylock` | live 2026-12-10, every 24 h | Next.js page data: 60 newest portfolio jobs, all roles; remote kept here, row sets `accept_unknown_country: false` | `gl` | no | one page (~6 days) | [greylock.md](sites/greylock.md) |
| `topstartups` | live 2026-12-10, every 24 h | HTML cards, one search per title phrase with `job_location=Remote`; relative dates converted; the site's "New" badge is stripped from titles | `ts` | no | 12 cards per phrase (~10 days) | [topstartups.md](sites/topstartups.md) |
| `dynamitejobs` | live 2026-12-10, every 12 h | `window.__PINIA_STATE__` on the remote development category page: 20 jobs, featured first; country codes from `locationSlugs` | `dyn` | no | one page (~2 days) | [dynamitejobs.md](sites/dynamitejobs.md) |
| `djangojobs` | live 2026-12-10, every 48 h | RSS with company, location and work mode fields; row sets `accept_unknown_country: false` (bare cities such as Toronto are unknown) | `dj-net` | no | 100 items (~10 days) | [djangojobs.md](sites/djangojobs.md) |
| `freshremoteroles` | live 2026-12-24, every 12 h | documented public JSON API, no key; engineering jobs, all pages | `frr` | no | none (all pages read) | [freshremoteroles.md](sites/freshremoteroles.md) |
| `remotely` | live 2026-12-24, every 6 h | documented public JSON API, no key; newest 1,000 jobs of every kind; row sets `accept_unknown_country: false` | `rly` | no | 10 pages (~17 h) | [remotely.md](sites/remotely.md) |
| `whoshiringdevs` | live 2026-12-24, every 6 h | RSS; mode and place read from the one-line description; row sets `accept_unknown_country: false` | `whd` | no | 50 items (~20 h) | [whoshiringdevs.md](sites/whoshiringdevs.md) |
| `startupjobs` | live 2026-12-24, every 12 h; its jobs are removed again after 6 days | public MCP server, no key; one search per wanted title | `suj` | no | 7 days asked for; newest jobs arrive about a day late | [startupjobs.md](sites/startupjobs.md) |
| `jazzhr` | live 2026-12-24, every 24 h | HTML list per company, then the JobPosting data on job pages whose title matches | `jz` | yes | none (whole board) | [jazzhr.md](sites/jazzhr.md) |
| `paylocity` | built 2026-12-24, **row off: terms not read yet** | page data (`window.pageData`) per company | `pcy` | yes | none (whole board) | [paylocity.md](sites/paylocity.md) |
| `accel`, `generalcatalyst`, `khosla`, `insightpartners`, `lererhippeau`, `purposejobs` | live 2026-12-27, every 12 or 24 h; in the Chrome extension before that | Getro page data (`__NEXT_DATA__`), two searches per board: remote US and remote anywhere | `getro` | no | 20 jobs per search (~2 days on Accel) | [getro.md](sites/getro.md) |
| `smartrecruiters` | deferred | JSON API per company, paged | `sr` | yes | none | [smartrecruiters.md](sites/smartrecruiters.md) |

Sites run by other services (LinkedIn and Indeed through TheirStack in
`TS`) are listed in the merger repo's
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

## Company websites (`company_url`)

`company_url` is the company's own website or blank, never a job board's, an
ATS's or a social site's page about it (`company_site()` in `core/urls.py`
drops those for every source).

- A website in the data already fetched is used as is.
- A source whose website sits on one more page can add a `company_site(http,
  job)` method. The run calls it only for new jobs without a website, once per
  company, at most 20 times a run, and stops at the first refusal. Simplify,
  Jobicy and Ashby do this.
- Not available, checked 2026-12-29: Built In (own pages only), Himalayas (API
  has none; company page answers 403), Jobgether and Fresh Remote Roles (their
  terms rule out reading pages by script), Remotely, Remote OK, Remotive,
  Working Nomads, a16z, the Getro boards and Django Jobs. Lever's board page
  has only a logo link, often to a careers site. Who's Hiring Devs' job pages
  sometimes name a link shortener as the website. The merger fills these when it knows
  the company from another site.

## How often each site is fetched (`interval_hours`)

The `interval_hours` column of the `Scrapers` tab, per site: `3` = every 3
hours, `24` = daily, `168` = weekly; blank = 6. The Apps Script timer reads
it every 10 minutes and starts this workflow only when a site is due; the
scraper fetches only the sites that are due (merger repo, `trigger.md`).
Respect each site's own limits (Remotive: at most ~4 calls a day; Jobicy:
at most hourly).

To fetch now: Actions tab → Scrape → **Run workflow**, with `site` set to
one site, or `force` ticked to fetch all.

## What to fetch: titles, options, flags

- **Titles:** `title_include` in the criteria is both the filter and the
  search terms. Each search site (Workable now; Himalayas, Jobicy and
  Remotive's `search` later) asks for each phrase, so adding
  `"platform engineer"` or `"data engineer"` there is the only edit needed.
  A site's `source.queries` overrides the list for that site. Format:
  merger repo, `criteria.md`.
- **Site options** (`criteria.source`): `queries`, `max_pages`, `category`,
  … are listed on each site's page. An unknown key makes the row
  `bad_criteria`, so a typo is never silently ignored.
- **Recorded searches** (`source.url`): a site whose address carries its filters
  takes one address or a list of them. Each is read on its own in every run and a
  job found twice is kept once. The extension's panel records them.
- **Flags** (clearance, public trust, government) never change what is
  fetched. They are set after fetching: from a site's own field when it has
  one, otherwise from phrases in the title and description. None of the
  sites checked on 2026-12-04 has a structured clearance or citizenship
  field. Each page's "Flags" section says what the site offers.

## Check frequency (pacing)

Sites differ a lot: a busy search can gain new matching jobs every hour,
while a small board may change once a week. Each fetch therefore measures
the site and writes four columns into its row of the Jobs `Scrapers` tab.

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

**Using it:** the suggestion is advice, not automatic. Copy it into the
site's `interval_hours` cell when it looks right, but keep the site's own
limits (Remotive: at most ~4 calls a day). Going much longer than the
suggestion risks missing jobs; going much shorter costs Actions minutes for
nothing.

## Title searches

Sites read a search text differently: startup.jobs wants the exact phrase
(`fullstack developer` and `a OR b` found 0 jobs on 2026-12-27), Himalayas
matches loosely. So the sites with a search box (Workable, Himalayas,
Jobgether, startup.jobs, TopStartups, Adzuna) get one search per
`title_include` phrase, and our own rules check every result again.

Each run writes the `searches` cell of the site's row, one part per title:
`fullstack: 20 found, 14 fit, usual 12.5` (`searches.py`).

- **found:** jobs the site returned for it, including ones another title found too.
- **fit:** those whose title passes `title_include` and `title_exclude`.
- **usual:** running average of `fit`; the newest run counts for a fifth.
- **partly read**, **not reached:** the site rate limited us during or before this
  title. The average stays as it was, and the next run starts there.

When a title with a usual of 5 or more has no fitting job, `last_counts` says
*"CHECK SEARCH 'fullstack': usually 12 fitting jobs, now none"*. The site may
have changed its search, or stopped reading the search text. The status stays
`ok`. The warning ends by itself once the average drops below 5.

## Keeping site pages current

Sites change their APIs without telling us. Three things catch it:

1. **Every run checks the response's fields.** Each adapter lists the
   fields it reads (`used_fields`) and every field seen at the last check
   (`known_fields`).
   - A missing used field sets the site's status to `changed`, names the
     field in `last_error`, and fails the workflow, so GitHub emails you.
   - A field never seen before is noted in `last_counts` as `new site
     fields: …`. It may be worth using.
2. **Zero matches or a `cap hit`** in `last_counts`, or a `stale` status,
   are signs to look at the site.
3. **References on each page** link the site's official docs,
   with the date they were checked. Recheck them when a site changes, before
   building or widening a site, and at least every 3 months.

When something changes:
1. Fetch one response and save it trimmed as the site's test fixture.
2. Fix the adapter and its two field lists.
3. Update the site page: field table, References date, and a History line.
4. Commit. The test `test_saved_responses_match_each_sources_field_lists`
   keeps the lists and the fixture in step.

## Adding or changing a site

1. Probe the site from this machine. Save a trimmed response to
   `tests/fixtures/<site>*.json`.
2. Write `src/scrapers/sources/<site>.py` with a `fetch()` that:
   - returns `Job` records,
   - calls `result.saw(item, "<posted-time field>")` for every raw item
     (this feeds `window_h` and the field check),
   - sets `complete=True` only when it read everything.
3. Set `used_fields` and `known_fields`. Register it in `SOURCES` in
   `run.py`. Add tests in `test_sources.py`.
4. Write `sites/<site>.md` with the same sections as the live pages,
   including References (official docs, checked date). Add it
   to the status table above.
5. Add a row to the `Scrapers` tab with `enabled` FALSE and an
   `interval_hours`. Run `python -m scrapers run --site <site> --dry-run`,
   then enable it.
