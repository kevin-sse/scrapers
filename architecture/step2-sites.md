# Step 2 sites: design and plan

Status: 2.1–2.8 built and live 2026-12-07 (2.7: company-discovery.md §8; 2.8: merger repo, merger.md step 4). Adzuna (API key) is built and waits for its key (sites/adzuna.md); no browser scraper is needed (merger repo, decisions D37). Every number here was measured on 2026-12-06 from
this machine, with the scraper's own user agent, unless a line says otherwise.

Step 2 adds one site for each way of fetching jobs, so every kind of source
has working code before the long tail (step 3) is added. Each site is one
adapter in this repo (`src/scrapers/sources/<site>.py`), one row in the Jobs
`Scrapers` tab, and one page in `sites/`. The run loop, filters, repeat check,
sheet writing and merger are shared and don't change per site.

## 1. The sites at a glance

| Site | Way of fetching | Endpoint | Key | Per call | Window | Company's own link | Interval | Prefix |
|---|---|---|---|---|---|---|---|---|
| Himalayas | JSON **search** API, page numbers | `himalayas.app/jobs/api/search` | optional, free | 20 jobs, ~150 KB | newest first; 3 pages per phrase | no | 6 h | `him` |
| Jobicy | JSON **feed** API, cursor | `jobicy.com/api/jobs` | no | 100 jobs, ~900 KB | last 7 days, all of it | no | 6 h | `jcy` |
| Working Nomads | JSON **list**, no paging | `workingnomads.com/api/exposed_jobs/` | no | ~38 jobs, ~190 KB | newest ~38 (~4 days) | **yes**: `url` redirects to it | 12 h | `wn` |
| We Work Remotely | **RSS** feed | `weworkremotely.com/categories/{feed}.rss` | no | ~25 jobs, ~200 KB | newest ~25 (~3 weeks) | no (homepage only) | 24 h | `wwr` |
| Greenhouse | **company board** API | `boards-api.greenhouse.io/v1/boards/{board}/jobs?content=true` | no | whole board, 0.1–6 MB | whole board | **yes**: it *is* the company's | 12 h | `gh` |
| Lever | company board API | `api.lever.co/v0/postings/{company}?mode=json` | no | whole board, ~80 KB | whole board | **yes** | 12 h | `lv` |
| Ashby | company board API | `api.ashbyhq.com/posting-api/job-board/{board}` | no | whole board, up to ~3 MB | whole board | **yes** | 12 h | `ab` |
| Remote Rocketship | **page data**: JSON embedded in the HTML (`__NEXT_DATA__`) | `remoterocketship.com/?page=N&…` | no | 20 jobs, ~470 KB | newest first; 3 pages | **yes** for ~half the jobs | 3 h | `rr` |
| Built In | **HTML cards**, no data feed | `builtin.com/jobs/remote/dev-engineering?page=N` | no | 25 jobs, ~320 KB | newest first; 3 pages | no | 12 h | `bi` |

Workable, Remote OK and Remotive (step 1) cover the other two cases: an
undocumented all-company search with a page token, and a plain JSON list
with terms that require a link back.

**Interval rule:** every interval is a multiple of 3 hours. The timer starts a
site up to 30 minutes early when another site is due, so sites on the same
3-hour grid share one workflow run and one merger run instead of each
costing its own (see section 4).

## 2. Shared architecture (what every site reuses)

```
Apps Script timer (every 10 min)
  └─ starts scrape.yml when any `scrapers` site is due
       └─ run loop: for each due site
            fetch (adapter) → Job records
            → filter (criteria: title, country, work mode, age, companies)
            → flags (clearance, public trust, government; negation-aware)
            → repeat check against the scrapers sheet
            → append to today's tab (US Central date), write the site's status row
  └─ 20 min later: merge.yml reads new rows, publishes one row per job to Jobs
```

What an adapter must do, and nothing more:

- Turn responses into `Job` records. Call `result.saw(item, <posted field>)`
  for every raw item, so the run records the feed's window (`window_h`) and
  notices fields that appear or disappear.
- Put the **company's own posting** in `job_url` when the site gives it, and
  keep the site's page in `apply_links` (contract, `job_url`).
- Set `complete=True` only when it read everything (a whole board, or a feed
  read to its end). Otherwise pacing uses the window.
- List `used_fields` (missing one → status `changed`, workflow fails, GitHub
  emails you) and `known_fields` (anything else seen is noted as new).

Shared HTTP (`scrapers/http.py`): 30 s timeout, 3 tries with backoff on
network errors, 429 and 5xx; at least 0.5 s between calls to the same host;
`get_json`, `get_text` (RSS and HTML), and `redirect_target` (reads where a
link-out points without following it).

One site failing never stops the others; its error goes to `last_error`.

## 3. Per site

Each section: what the site supports, the best way to read it, the risks, and
how each risk is handled.

### 3.1 Himalayas (JSON search API)

**Supports:** search by keyword with `q`, plus `country`, `worldwide`,
`exclude_worldwide`, `seniority`, `employment_type`, `company`, `timezone`,
`sort=recent`, `page`. 20 results a page, no cursor (the response says so).
Fields: `guid` (the job's Himalayas URL), `title`, `companyName`,
`companySlug`, `locationRestrictions` (country names; empty = worldwide),
`timezoneRestrictions`, `minSalary`/`maxSalary`/`currency`/`salaryPeriod`,
`seniority`, `pubDate` (Unix seconds), `description` (HTML),
`applicationLink`.

**Best way:** one search per `title_include` phrase with `country=US` and
`sort=recent`, up to `max_pages` (default 3) pages, stop on an empty page.
Dedupe on `guid`. `job_id` = `him-` + hash of the `guid` URL (the API has no
numeric id).

**Risks and handling:**

| Risk | Handling |
|---|---|
| Keyless calls share one public allowance with every other caller; a busy hour can return 429 | Retries with backoff; 9 phrases × 3 pages = 27 calls a run, every 6 h. If 429s show up in `last_error`, add a free key (60/min, 10,000/day) as an Actions secret `HIMALAYAS_API_KEY` |
| Terms: apply actions must use `applicationLink`; show Himalayas as the source; don't pass jobs to other job boards or aggregators | `apply_links` holds the Himalayas link (`applicationLink` minus its `utm_` tag is the same URL); `job_site` = `himalayas`. The sheets are private and feed only AiRG, not another job board |
| Terms: re-read daily and drop jobs no longer in the feed | Not done today: no site removes closed jobs. Step 3 adds a closed-job check for all sites |
| Search results are cached up to an hour | Harmless: the interval is 6 h |
| `totalCount` is wrong (says 5,000) | Paging stops on an empty page, not on the count |

### 3.2 Jobicy (JSON feed API with cursor)

**Supports:** `count` 1–100, `cursor` (valid 24 h), `geo` (`usa`, `europe`,
…; comma = OR), `industry` (`engineering`, …), `level`, `type`, `employer`,
`tag` (keyword, 2–140 characters), `order`. Only jobs from the last 7 days.
Fields: `id`, `url`, `jobTitle`, `companyName`, `companySlug`, `jobGeo`
(e.g. `UK, USA`), `jobLevel`, `jobType`, `pubDate`, `salaryMin`,
`salaryMax`, `salaryCurrency`, `salaryPeriod`, `jobDescription`.

**Best way:** `geo=usa&industry=engineering&count=100`, follow `nextCursor`
until `hasMore` is false (up to `max_pages`, default 5). That reads the whole
7-day feed, so the fetch is `complete`. `job_id` = `jcy-{id}`.

**Risks and handling:**

| Risk | Handling |
|---|---|
| Terms: start a pass at most hourly, never at minute :00, follow cursor pages one after another | Interval 6 h; the timer's runs start at odd minutes (:x6); pages are fetched in order |
| Terms: credit Jobicy and send applicants to the original job URL | `job_site` = `jobicy`; `job_url` and `apply_links` are the Jobicy URL |
| Terms: mark closed jobs unavailable | Same as Himalayas: step 3 closed-job check |
| 429 | Retries; the API sends `Retry-After`. 30 requests/second is far above our 1–5 calls |
| `industry=dev` silently maps to `engineering` | The default is the real slug `engineering` |

### 3.3 Working Nomads (JSON list, no id)

**Supports:** nothing: one URL, no parameters, no paging, no API docs
(`/api` and `/terms` are 404; robots.txt blocks nothing). ~38 newest jobs.
Fields: `url`, `title`, `company_name`, `category_name`, `tags`, `location`,
`pub_date`, `description`.

**Best way:** one call; keep `category_name` = `Development` (option
`category`). The job's `url` (`/job/go/{n}/`) is a link-out that **redirects
to the company's own page**, so for each Development job the adapter reads
that redirect (no page download) and puts the company's link in `job_url`.
`job_id` = `wn-{n}` from the URL.

**Risks and handling:**

| Risk | Handling |
|---|---|
| Window is only ~38 jobs (a few days) | Interval 12 h; pacing warns if the window gets shorter than the time between fetches |
| One extra request per Development job | ~10–20 lightweight requests, spaced 0.5 s apart |
| The redirect target carries tracking tags (`utm_…`) | `clean()` removes tracking parameters before writing |
| No terms published | Public JSON endpoint meant for reuse; we read it twice a day |

### 3.4 We Work Remotely (RSS)

**Supports:** one RSS 2.0 feed per category; ~25 newest items each. Item tags:
`title` (`Company: Title`), `link` (with `utm_` tags), `guid` (clean job
URL), `pubDate` (RFC 822), `region` (e.g. `USA Only`, `Anywhere in the
World`), `category`, `description` (HTML; starts with the company's
headquarters and homepage).

**Best way:** the combined programming feed `remote-programming-jobs`
(option `feeds` takes more), parse with the standard XML parser, split the
title on the first `: `, take the homepage from the description as
`company_url`. `job_id` = `wwr-` + hash of `guid`.

**Risks and handling:**

| Risk | Handling |
|---|---|
| **Terms**: a search snippet of their API terms says storing their data is prohibited; the page itself is behind Cloudflare and couldn't be read (403 on 2026-12-06) | D34: read only the public feed, once a day, no blocking workaround |
| Cloudflare could start blocking the feed | The fetch fails with an HTTP error → `last_error`; we don't try to get around it |
| Window ~25 items | Feed covers ~3 weeks at today's volume; 24 h is enough |

### 3.5 Greenhouse, Lever, Ashby (company boards)

**Supports:** one public call per company returns all its open jobs. No
login, no stated limits (Greenhouse: "may be rate limited"; Lever's docs say
published jobs "may be scraped by third parties"). **None of them lists its
companies**, so a company list is needed.

| | Greenhouse | Lever | Ashby |
|---|---|---|---|
| Fields used | `id`, `title`, `absolute_url`, `location.name`, `offices`, `first_published`, `company_name`, `content` (HTML escaped twice) | `id`, `text`, `hostedUrl`, `applyUrl`, `createdAt` (ms), `workplaceType`, `country`, `categories.location`, `salaryRange`, `descriptionPlain` | `id`, `title`, `jobUrl`, `applyUrl`, `publishedAt`, `isListed`, `workplaceType`, `address`, `secondaryLocations`, `compensation`, `descriptionHtml` |
| Remote flag | none: from location text | `workplaceType` | `workplaceType` (not `isRemote`: true for hybrid jobs too) |
| Company name | in each job | not given: from the company list | not given: from the company list |
| Name case | ignored | **matters** (`spotify` works, `Spotify` is 404) | ignored |
| `job_id` | `gh-{board}-{id}` | `lv-{id}` | `ab-{id}` |

**Best way:** each site's criteria hold its company list in
`source.boards` (a list of names, or `{"name": "Company"}` pairs for
Lever and Ashby). The first list comes from the company job links already
in the Rocketship sheet: **59 Greenhouse, 53 Ashby and 18 Lever companies**
(2026-12-06). Each fetch reads every board (`complete`), so pacing doesn't
apply a window.

**Company discovery** (`company-discovery.md`) grows the lists later in step
2: the Remote Rocketship adapter's company links (each run adds new boards),
the Y Combinator list, and Hacker News "Who is hiring". A `_companies` tab
replaces the `source.boards` cell once the lists outgrow one cell.

**Risks and handling:**

| Risk | Handling |
|---|---|
| A company leaves the ATS or renames its board → 404 | A 404 is a **company** error, not a site error: noted in `last_counts` (`boards gone: x`), the other boards continue. Remove it from the list when it repeats |
| Big boards (Stripe ~6 MB, Ramp ~3 MB) cost time | 130 boards ≈ 2 minutes a run at 12 h. Discovery's size gate (`max_open_jobs` 100) keeps big companies out |
| A board name guessed from another company's slug points to the wrong company | Only names taken from real job links go into the list; guesses (YC slugs) must match the company's website first (`company-discovery.md` §4.3) |
| Lever EU companies live on `api.eu.lever.co` | Not in the first list; added when discovery finds one |
| No remote flag on Greenhouse | Location text is classified (`Remote - US`, `United States (Remote)`); unknown stays as "unknown country", which the criteria accept |

### 3.6 Remote Rocketship (page data, plain HTTP)

**Supports:** the listing page embeds its jobs as JSON in `__NEXT_DATA__`
(`props.pageProps.initialJobOpenings`), 20 per page, filtered by the URL's
query (`jobTitle`, `locations`, `seniority`, `companySize`, `sort`, `page`).
Fields: `id`, `roleTitle`, `slug`, `url` (the company's ATS posting for about
half the jobs), `created_at`, `salaryRange`, `locationType`, `location`,
`company` (`name`, `slug`, `homePageURL`, `employeeRange`, `foundedYear`).

**Best way:** plain HTTP, no browser: the JSON is in the first response
(checked 2026-12-06). It moves from `job_scraper` (Playwright) into this
repo, with the same query as `job_scraper/job_config.json` and up to 3 pages.
`job_id` = `rr-{id}`, the same ids `job_scraper` wrote, so the merger matches
them to rows already published.

**Moving it over** (one run, in this order): add the adapter; change the
`remoterocketship` row's `scraper` to `scrapers` and `sheet` to the scrapers
sheet; set its `merged_through` to the scrapers sheet's current position (the
old value counts rows of the Rocketship sheet); let one run pass; then turn
off `job_scraper`'s workflow. The old Rocketship sheet stays as history.

**Risks and handling:**

| Risk | Handling |
|---|---|
| Terms forbid scraping (D32: owner keeps it; public pages only, every 3 h) | Unchanged |
| The page drops `__NEXT_DATA__` or renames fields | Missing data → `changed` status and a failed workflow (email) |
| Cloudflare or a bot check starts blocking plain HTTP | The fetch fails visibly; no workaround is attempted. The Playwright scraper stays in git as the fallback |
| Saves Actions minutes | `job_scraper` used ~2 billed minutes a run for the browser; this adds a few seconds to the scrapers run |

### 3.7 Built In (HTML cards)

**Supports:** HTML list pages, 25 cards each, `?page=N`; each card carries
`data-id` markers: `job-card` (with the job id), `job-card-title` (link and
title), `company-title`, an age (`3 Days Ago`), work mode, location (or a
"2 Locations" tooltip listing them), salary (`125K-140K Annually`), level,
and a summary. The page's JSON-LD holds titles and URLs but no company.

**Best way:** read the cards by their `data-id` markers; the adapter reports
each marker as a "field", so a page redesign that drops one shows `changed`.
`posted_at` = today minus the card's age. `company_url` = the Built In company
page. `job_id` = `bi-{id}`.

**Risks and handling:**

| Risk | Handling |
|---|---|
| **Terms** forbid bots, spiders and scrapers (Community Terms §3(f)); robots.txt allows `/jobs` | D34: public list pages only, twice a day, no blocking workaround |
| HTML changes more often than APIs | Marker-based parsing; a missing marker → `changed`; the saved page is the test fixture |
| Ages are rounded ("3 Days Ago"), so `posted_at` can be off by a day | `max_age_days` is 7, so a day's error doesn't drop real jobs |
| No company link (Easy Apply jobs apply on Built In) | `job_url` is the Built In page; the merger adds the company's link when another site has the same job |

## 4. Efficiency and the minutes budget

All four repos are private, so they share GitHub Free's 2,000 Actions minutes
a month. GitHub rounds each job up to a whole minute.

| Workflow | Today | After step 2 |
|---|---|---|
| `scrape.yml` | 8 runs/day × 1 min | 8 runs/day × 1–3 min (boards add ~2 min twice a day) |
| `merge.yml` | 8 × 1 min | 8 × 1 min |
| `job_scraper` (browser) | 8 × 2 min | **0** (moved into `scrape.yml`) |
| Total | ~32 min/day ≈ 960/month + `TS` | ~30 min/day ≈ 900/month + `TS` |

`TS`'s own use isn't measured here: check Settings → Billing → Actions. Ways
to stay efficient:

- **One grid:** all intervals are multiples of 3 h, so due sites share runs.
- **Read only what's new:** search sites use `sort=recent` and a page cap;
  feeds are read once; boards are read whole but only every 12 h.
- **Pacing advice:** after 24 h each site's `suggested_interval_h` shows
  whether its interval is too short (wasted calls) or too long (missed jobs).
- **Fail fast, never retry forever:** 3 tries per request, 30 minute job
  timeout.

## 5. Build order and done-when

| # | Work | Done when |
|---|---|---|
| 2.1 | `get_text`, `redirect_target`, Unix-time dates, place lists in the shared code | Unit tests pass |
| 2.2 | Himalayas, Jobicy, Working Nomads adapters, saved responses, site pages | Fixture tests pass; `--dry-run` prints rows; a real run fills today's tab; a second run adds 0 |
| 2.3 | Greenhouse, Lever, Ashby adapters; `source.boards` seeded from the 130 companies | Same checks; a 404 board shows in `last_counts` without failing the site |
| 2.4 | Remote Rocketship adapter; move the row; retire `job_scraper` | Two timer runs write `rr-` rows to the scrapers sheet; merger publishes no duplicates |
| 2.5 | WWR and Built In adapters (D34) | Same checks as 2.2 |
| 2.6 | `Scrapers` rows for every site, enabled, intervals from section 1 | Timer starts each site on time for a day |
| 2.7 | Company discovery v1 (Rocketship links, YC, HN) | New boards appear in the lists each week |
| 2.8 | Merger: "same role, different site" matching, `_merges` review tab, per-site new/unique counts | Workable and board-only jobs pick up the company's link |

## 6. Decisions for the owner

| Decision | Outcome |
|---|---|
| Built In and We Work Remotely terms forbid scraping or storing, like Remote Rocketship | **Decided 2026-12-07 (D34):** apply D32's rule to both: public pages only, at most twice a day, no blocking workaround, stop if they block us |
| Himalayas key | Start without; add a free key only if 429s appear |
| VC portfolio boards (Getro, Consider) | Not in step 2: their data comes from internal endpoints, not public pages |
