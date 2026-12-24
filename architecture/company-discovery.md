# Company discovery

Status: v1 built 2026-12-07 (`companies.py`, `discovery.py`). Sources live:
Jobs-sheet ATS links, HN, YC, That Startup Job. Common Crawl and search are still to come. See
"What v1 built" at the end for where the build differs from this design.

**Goal (owner, 2026-12-03):** small-to-mid, newer companies that are hiring.
Big companies are out: after one rejection they block re-applying for months.

How `scrapers` builds and keeps the list of companies it polls on
Greenhouse, Lever and Ashby (since 2026-12-24 also JazzHR and Paylocity, whose
boards come only from links, never from guessed names), aiming at **every company that hires remote US
software engineers** on those systems.

## 1. How the APIs work (from their docs, plus tests)

| | Greenhouse | Lever | Ashby |
|---|---|---|---|
| Docs | `docs.greenhouse.io/job-board.html` | `github.com/lever/postings-api` | `developers.ashbyhq.com/docs/public-job-posting-api` |
| List a company's jobs | `GET boards-api.greenhouse.io/v1/boards/{token}/jobs` | `GET api.lever.co/v0/postings/{site}?mode=json` (EU companies: `api.eu.lever.co`) | `GET api.ashbyhq.com/posting-api/job-board/{name}` |
| Login needed to read | No (only applying needs a key) | No (only applying needs a key) | Not mentioned; works without |
| **List of all companies** | **None** | **None** ("Each company currently only has one site") | **None** |
| Company name in response | `GET /v1/boards/{token}` → `name` | No | No |
| Rate limits stated | "Requests may be rate limited for security and traffic reasons" (no numbers) | Only for applying (2/s) | None stated |
| Useful options | `content=true` adds descriptions; `GET …/jobs/{id}` for one job | `skip`, `limit`, filters `location`, `commitment`, `team`, `department`, `level` | `includeCompensation=true`; `workplaceType` is the true remote flag (`isRemote` is also true for hybrid, per the docs) |
| Unknown company | `404` | `404` | `404` |
| **Name case** (tested) | Ignored: `stripe` = `Stripe` = `STRIPE` | **Matters**: `spotify` works, `Spotify` is `404` | Ignored: `ramp` = `Ramp`, `ashby` = `Ashby` |

**None of them publishes a company directory.** Each call is for one company
you must already know, so the list is built from other sources and checked
against the API.

**Workable is different:** `jobs.workable.com/api/v1/jobs?query=…&location=…&workplace=remote`
searches all Workable companies at once (286 remote US "software engineer"
jobs on 2026-12-03, paged by token, company name and website included). It is
not in Workable's public docs and could change, but it needs no company list,
so Workable moves into v1 (see `sources.md`).

## 2. Targeting small, newer companies

None of the ATS APIs says how big or how old a company is. Signals that do
exist (tested 2026-12-03):

| Signal | Where | Tested |
|---|---|---|
| Employee range, founded year, funding | **Remote Rocketship** job data: `company.employeeRange` (e.g. `51,200`), `foundedYear`, `fundingData`; each job's `url` is the company's ATS posting | 20 jobs per page, plain HTTP |
| Stage, headcount | **Getro** VC portfolio boards: `organization.stage` (e.g. `seed`), `headCount` | first page only |
| Team size, batch, launch date | **YC list**: `team_size`, `batch`, `launched_at`, `isHiring` | 950 companies are hiring, ≤ 200 people, launched 2022 or later |
| Open-job count | Any ATS board (the poll itself) | 74 Ashby boards: 36 have ≤ 10 open jobs; big ones stand out (Airwallex 516, Halter 255, Doctolib 137) |
| Board is new | Common Crawl: names in the newest crawl that weren't in earlier ones | **Unreliable** — crawl sampling noise (§3.2) |

**Size gate**, applied when a company is checked and on every poll, from the
`_default` criteria (new keys, to add to `criteria.md`):

- `max_employees` (default `500`) — when a source gives employee count/range.
- `max_open_jobs` (default `100`) — always available; a board with more open
  jobs is treated as a big company.
- `min_founded_year` (default none) — when a source gives it.
- `accept_unknown_size` (default `true`).

A company failing the gate goes to `_rejected` with reason `too_big`
(re-checked after 90 days), so it's never polled.

## 3. Where company names come from

Tested 2026-12-02/03:

| # | Source | How | Tested result | Cost | v1? |
|---|---|---|---|---|---|
| R | **Remote Rocketship** | Each job's `url` is the company's ATS posting → board name; `employeeRange` / `foundedYear` come with it, so only small/new ones are kept | 1 page: 20 jobs with ATS links (e.g. `boards.greenhouse.io/coalition/…`) | Free; plain HTTP | **yes** (via the Remote Rocketship scraper) |
| D | **Y Combinator list** | `yc-oss.github.io/api/companies/all.json` (open-source mirror): 6,413 companies. Filter: hiring, ≤ 200 people, launched 2022+ → **950**. Try each YC slug as a board name; if none, look for ATS links on the company website (`/`, `/careers`, `/jobs`) | Slug guess: **45 of 150 (30%)** (Ashby 37, Greenhouse 8, Lever 3). Website check on 60 misses: **10 more (17%)**, almost all Ashby. Some guesses may be a *different* company (§4.3) | Free; 3–6 requests per company | **yes** |
| V | **VC portfolio boards** | Getro / Consider boards list jobs at venture-backed startups with ATS links | first page only (see `merger/architecture/job-sites.md`) | Free | later |
| B | **Hacker News "Who is hiring?"** | Monthly thread via `hn.algolia.com/api/v1/items/{id}`; pull ATS links from comments (unescape HTML first — HN writes `/` as `&#x2F;`) | Dec 2026 thread, 156 posts in: 17 Ashby, 2 Lever, 1 Greenhouse | Free | **yes** (last 12 months once, then monthly) |
| T | **That Startup Job** | US-remote list (`/list?f=<base64 filter>&page=N`, 20 jobs a page, server-rendered); companies with a `title_include` match become name/website guesses, tried on each ATS like YC | 2026-12-10: 5 pages (100 jobs, all roles) → 1 new company | Free; `tsj_pages` requests a week (default 5) | **yes** ([thatstartupjob.md](sites/thatstartupjob.md)) |
| P | **Linked pages** (`pages` finder) | Public pages that link to portfolio companies' Greenhouse/Lever/Ashby boards; default Impact Engine `/jobs`; list set by the discovery row's `pages` option | every discovery run, one request a page | Free | **live** 2026-12-10 |
| F | **By hand** | Add a row to `_companies` | — | Free | **yes** |
| C | **Common Crawl index** | Free web archive, re-crawled monthly; its index lists every crawled URL under `jobs.ashbyhq.com/*` etc. | One crawl: **1,119 Ashby, 3,956 Greenhouse, 0 Lever**; 4 crawls: **3,030 Ashby** (§3.1–3.2) | Free; ~15 min, flaky | later — local script first |
| E | **Web search** | Brave Search API, `site:jobs.lever.co "software engineer" remote` | Not run | $5 / 1,000 searches, $5 free credit a month. **Verify** `site:` support. Google's API is closed to new customers, ends 2027-01-01 | later — mainly for Lever |
| A | **Job-board apply links** | Pull ATS links out of RemoteOK / Remotive / Workable jobs | **1 link in 135 jobs** (RemoteOK 100, Remotive 15, Workable 20) | Free | later, if ever |

### 3.1 Common Crawl numbers

One crawl (`CC-MAIN-2026-47`, November 2026), every URL under each host:

| System | URLs in the crawl | Distinct company names |
|---|---|---|
| Ashby | 4,456 | **1,119** |
| Greenhouse (`boards.` + `job-boards.greenhouse.io`) | 71,884 | **3,956** (2 of 28 index pages failed after 5 retries) |
| Lever | 29 | **0** — Lever's `robots.txt` blocks Common Crawl's bot (`User-agent: CCBot / Disallow: /`) |

Each crawl is a sample, so older crawls add more names. Names are unchecked:
some are junk (`css`); the check step throws those out. Lever companies have
to come from B, D, E, F and R.

### 3.2 New boards between crawls

Ashby names per crawl (2026): January 934, June 1,878 (2 of 8 index pages
failed), October 1,079, November 1,119. **All four together: 3,030** — each
crawl samples different pages, so combining crawls nearly triples the list.

339 November names appeared in none of the three earlier crawls, but a
sample shows they are mostly **not** new companies (`amplitude`, `docplanner`,
`hiya`): they were just missed by earlier samples. So "new in the crawl" is
not a reliable "new company" signal. Use crawls for the **backfill** (union of
the last ~6), and judge size/age with the signals in §2 instead.

### 3.3 Reading a company name out of a URL

| URL shape | Name |
|---|---|
| `boards.greenhouse.io/{x}`, `job-boards.greenhouse.io/{x}` | `x` |
| `boards.greenhouse.io/embed/job_app?for={x}` (and other `embed/…?for=`) | the `for` value, not `embed` |
| any URL with `gh_jid=` on a company's own site | no board name → skip |
| `jobs.lever.co/{x}` | `x`, region `us` |
| `jobs.eu.lever.co/{x}` | `x`, region `eu` (checked on `api.eu.lever.co`) |
| `jobs.ashbyhq.com/{x}` | `x` |

Names are URL-decoded and **stored exactly as seen**. Duplicates are found by
comparing lowercase. Greenhouse and Ashby ignore case, so their names are
stored lowercase; Lever keeps the case it was seen with.

### What doesn't work

- **Sitemaps:** `jobs.ashbyhq.com`, `jobs.lever.co`, `job-boards.greenhouse.io`
  have none (`404` or redirect).
- **Google Custom Search API:** closed to new customers.

## 4. Pipeline

```
 sources ─► candidate (ats, slug, region, source, name hint)
              │ already in _companies or recently rejected? → drop
              ▼
           check: one list call
              │ 404 → _rejected (re-checked after 90 days)
              │ timeout / 429 / 5xx → stays a candidate, retried next discovery run
              ▼ 200
           size gate (§2) → too big? → _rejected (too_big)
              ▼
           classify with the jobs returned → interval (§4.1)
              ▼
           add to _companies + _company_state
```

### 4.1 How often each company is polled

Each company has an **interval** from its last poll:

| Interval | When | Meaning |
|---|---|---|
| every run (`hot`) | Last poll found an **open** job matching title + location criteria (job age ignored) | Hiring what you want now |
| 24 h (`warm`) | Has open jobs, none matching | Hiring, not engineers |
| 7 days (`cold`) | No open jobs | Quiet; a `200` with zero jobs is **not** a failure |
| off (`dead`) | `404` on 3 polls in a row | Board gone; re-checked once after 90 days |

Only a `404` counts toward `dead`. Timeouts, `429` and `5xx` never do.

### 4.2 Picking which companies a run polls

One queue, no calendar:

1. A company is **due** when `now − last_polled_at ≥ interval − 2 h` (the
   2 hours absorb GitHub's late starts).
2. Sort due companies: `hot` first, then the rest by oldest `last_polled_at`.
3. Poll from the top until the **run budget** is used: `poll_budget_per_run`,
   default **1,500** requests, shared by all ATS sites.
4. A newly added company gets a random `last_polled_at` within its interval,
   so a backfill of 4,000 names doesn't all come due in the same run.

A dropped or failed run needs no special handling: everything it skipped is
still due, and the oldest go first next time. If due work keeps exceeding the
budget, the run log says so (`due 2,300 · polled 1,500`), and that's the
signal to raise the budget or drop `cold` companies.

### 4.3 Checking YC name guesses

A YC slug like `notion` may be a different company's board. Greenhouse returns
the board's name: compare it to the YC name. For Lever and Ashby, which return
no name, accept the YC name only if the YC company's website domain or name
appears in one of the board's job URLs or descriptions. Otherwise keep the
board, but its display name is the slug and `source` is `yc-unverified`.

## 5. Load and cost

Scrape runs **every 6 hours** (decided 2026-12-03), so `hot` companies are
polled every run. Rough numbers for 10,000 companies (say 1,000 hot, 5,000
warm, 4,000 cold): 4,000 + 5,000 + ~600 ≈ 9,600 polls a day, about 2,400 per
run at 4 runs a day. The size gate (§2) should cut the list well below 10,000.

- **Budget:** `poll_budget_per_run` default **2,500**.
- **Requests:** 3 ATS hosts × 2 requests/second ≈ 6/s → 2,500 polls ≈ 7 min,
  plus Greenhouse description calls for matched jobs only, plus retries.
  Set `timeout-minutes: 30`; log a warning if a run takes over 20 minutes.
- **Greenhouse lists** are fetched **without** `content=true` (Stripe's board
  is ~6 MB with it); descriptions only for jobs that pass title + location.
- **GitHub Actions minutes:** GitHub Free gives private repos $12/month of
  Actions usage, about 2,000 minutes at the 2-core Linux rate ($0.006/min).
  Scrape at 4 runs/day × ~8 min ≈ 970 min/month, leaving room for the merger
  and discovery. Watch it as more scrapers are added (decided: every 6 h,
  private repos).
- **Google Sheets:** ~5 requests per run (§6), far under 60/min.

## 6. Where it lives

### Sheet tabs (this scraper's own sheet)

Split by who writes, so neither overwrites the other:

**`_companies` — yours.** The scraper never edits existing rows; discovery
only **appends** new ones.

| Column | Holds |
|---|---|
| `ats` | `greenhouse`, `lever`, `ashby` |
| `slug` | Board name, as stored per §3.3 |
| `region` | `us` or `eu` (Lever only) |
| `company` | Display name (Greenhouse API name, verified YC name, HN text, or slug) |
| `enabled` | `TRUE` / `FALSE` — set it to stop polling a company |
| `source` | `remoterocketship`, `yc`, `yc-unverified`, `hn`, `commoncrawl`, `vc-board`, `search`, `manual` |
| `added_at` | Date |

**`_company_state` — the scraper's.** Fully rewritten at the end of each run
(one clear + one write; ~10,000 rows × 8 columns ≈ 80,000 cells, under
Google's suggested 2 MB per request). No row-by-row writes, so sorting or
editing `_companies` mid-run can't misplace anything. Columns: `ats`, `slug`,
`tier`, `last_polled_at`, `last_match_at`, `jobs`, `matches`, `fails`.

**`_rejected`** — `ats`, `slug`, `source`, `checked_at`, `reason`. Appended.

Both workflows below use the **same concurrency group**, so a scrape and a
discovery run never write these tabs at the same time.

### Workflows

| Workflow | Schedule | Does |
|---|---|---|
| `scrape.yml` | every 6 h | Polls due companies within the budget, plus the job boards |
| `discover.yml` | weekly + by hand | Sources D and B (and F rows with no state yet); checks and classifies new candidates, up to 1,000 checks per run |

Common Crawl (C) starts as a **local script** you run by hand monthly; it
writes candidates to the sheet and `discover.yml` checks them. It becomes a
workflow only if it proves worth it.

## 7. Build order

Workable comes first and needs none of this (owner, 2026-12-03). Then:

1. `_companies` / `_company_state` / `_rejected`, the queue (§4.2) and the
   size gate (§2), seeded by hand + **D (YC, filtered to 950)** + **B (HN,
   last 12 months)**.
2. **R (Remote Rocketship)** — once its scraper exists, its ATS links with
   size and founding year feed this list.
3. **C (Common Crawl)** local script — the big Greenhouse/Ashby backfill
   (union of the last ~6 crawls).
4. **E (search)** — mainly for Lever, which Common Crawl can't see.
5. **A** — only if later job boards carry ATS links.

## 8. What v1 built (2026-12-07)

- **One workflow, not two.** Discovery is the `discovery` row of the Scrapers
  tab (scraper `scrapers`, every 168 h). The timer starts it like any site, and
  it runs inside `scrape.yml`, so the "same concurrency group" rule holds by
  construction. There is no `discover.yml`.
- **Sources, best first:** ATS links in the Jobs sheet's last 14 date tabs
  (`jobs`; this covers Remote Rocketship and every other site, so R became
  "our own data"), HN "Who is hiring?" for the last 12 months (`hn`), and the
  YC hiring list (`yc`): remote, ≤ 200 people, launched 2022 or later. YC
  guesses each company's YC slug and website name on Ashby, then Greenhouse,
  then Lever.
- **Each candidate is read once.** 404 on every guess → `_rejected` ("no such
  board", or ats `none` for a YC company with no board anywhere). More than
  `max_open_jobs` (100) open jobs → `_rejected`. Otherwise → `_companies`, and
  its first state row is written from that read. Rejections are retried after
  90 days. `max_checks` (300) caps the board calls per run; the rest wait for
  next week.
- **The size gate is open jobs only.** No source gives employee counts for
  HN and Jobs-sheet companies, so `max_employees` is not used.
- **`_company_state.tier`** replaces `interval`: `hot` (matches last time;
  every run), `warm` (jobs but no match; 24 h), `cold` (no jobs; 7 days),
  `dead` (3 404s in a row; rechecked after 90 days). Timeouts, 429s and 5xx
  never count against a board. Matches ignore posting age, so a board stays
  hot while it posts the roles we want.
- **ATS sites poll from `_companies`.** Each run takes up to `max_boards`
  (200) due boards, hot first, then the longest waiting. Boards still in a
  site's `source.boards` criteria move into `_companies` (source `criteria`)
  on its next run; after that the criteria list is no longer needed.
- Options (the `discovery` row's `criteria` → `source`): `max_open_jobs`,
  `max_checks`, `jobs_days`, `hn_months`, `yc_max_team`, `yc_min_launch_year`.

## 9. Open questions

1. Size gate defaults: `max_employees` 500, `max_open_jobs` 100 — right
   numbers for you?
2. Lever and Ashby don't return a company name. When no source gives one, is
   the slug (e.g. `ramp`) good enough as the display name?
3. Workday (seen in the HN thread) has no simple public API; out of scope for
   this repo.
