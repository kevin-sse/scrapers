# Sources

Status: draft for review, 2026-12-02 (rev 2, after architecture review).
Build order is in `merger/ROADMAP.md`: step 1 = workable, remoteok,
remotive; step 2 = WWR, Working Nomads, Jobicy, himalayas, greenhouse, lever,
ashby; smartrecruiters later. Facts below come from live responses
fetched on 2026-12-02. Items marked **verify** were not confirmed and must be
checked when building that adapter.

Each source is one `site` row in the Jobs `Scrapers` tab.

## Summary

| Site | Kind | Calls per run | Company list needed | Prefix | Remote signal | Country signal | Description in list? |
|---|---|---|---|---|---|---|---|
| `greenhouse` | ATS | 1 per company | yes | `gh` | none — location text only | location text | yes (HTML, escaped) |
| `lever` | ATS | 1 per company | yes | `lv` | `workplaceType` | `country` (ISO) | yes (plain) |
| `ashby` | ATS | 1 per company | yes | `ab` | `workplaceType` (**not** `isRemote`) | `address.postalAddress.addressCountry` | yes (plain) |
| `workable` | ATS, all-company search | 1+ per query (paged) | **no** | `wk` | `workplace` | `location.countryName`, `locations[]` | yes (HTML) |
| `smartrecruiters` | ATS | 1+ per company (paged) | yes | `sr` | `location.remote` / `hybrid` | `location.country` | no |
| `remoteok` | job board | 1 | no | `rok` | all remote | location text | yes (HTML) |
| `remotive` | job board | 1 | no | `rmt` | all remote | `candidate_required_location` text | yes (HTML) |
| `himalayas` | job board | 1–few (search) | no | `him` | all remote | `locationRestrictions[]` | yes |

`desc_sig` (the merger's description signature, see the merger repo's
`scraper-contract.md`) is filled from the description wherever the list has
one, and left blank otherwise; no extra calls are made just for it.

ATS = applicant tracking system, the software a company posts its jobs with.
ATS feeds give the company's own posting, so their apply link goes straight to
the company's form; job boards often link to their own page first.

## ATS sources

Companies come from the `_companies` tab of this scraper's sheet
([design.md](design.md#companies)). The ATS payloads for Lever and Ashby do not
include the company name, so it comes from that tab.

### greenhouse

- `GET https://boards-api.greenhouse.io/v1/boards/{board}/jobs?content=true`
  — the whole board in one response (Stripe: 762 jobs, ~6 MB).
- `job_id`: `gh-{board}-{id}`, board **lowercased** (Greenhouse ignores case, so `Stripe` and `stripe` are one board).
- `title` ← `title`; `company` ← `company_name`.
- `job_url` ← `absolute_url`. This can be the company's own careers page with
  `?gh_jid=` (Stripe: `stripe.com/jobs/search?gh_jid=8172510`).
  `apply_links` = `absolute_url`, then
  `https://job-boards.greenhouse.io/{board}/jobs/{id}` (**verify** that this
  URL works for boards with a custom careers page).
- `posted_at` ← `first_published` (`updated_at` changes on every edit).
- Location: `location.name` free text, e.g. `"Seattle, San Francisco, New York City"`;
  `offices[].name`. No remote field: work mode and country come from this text
  ([design.md](design.md#location)).
- Description: `content` is HTML with the HTML escaped once more
  (`&lt;h2&gt;`) → unescape, then strip tags.
- Salary: not in this response → blank.

### lever

- `GET https://api.lever.co/v0/postings/{company}?mode=json` — all postings in
  one response (Spotify: 103). `skip`/`limit` work if ever needed.
- `job_id`: `lv-{id}` (`id` is a UUID).
- `title` ← `text`; `job_url` ← `hostedUrl`; `apply_links` ← `applyUrl`, `hostedUrl`.
- `posted_at` ← `createdAt` (Unix milliseconds).
- `work_mode` ← `workplaceType` (`remote`, `hybrid`, `on-site`, `unspecified`).
- Country ← `country` (ISO); location ← `categories.allLocations` or
  `categories.location`.
- Salary ← `salaryRange` {min, max, currency, interval} when present.
- Description ← `descriptionPlain` + `additionalPlain` + `lists[].content` (HTML).
- A wrong company name returns `404 {"ok":false,...}` → company error, not
  site error.

### ashby

- `GET https://api.ashbyhq.com/posting-api/job-board/{board}?includeCompensation=true`
  (Ramp: 177 jobs, ~3 MB).
- `job_id`: `ab-{id}` (UUID). Skip rows with `isListed: false`.
- `title` ← `title` **trimmed** (seen with a leading space).
- `job_url` ← `jobUrl`; `apply_links` ← `applyUrl`, `jobUrl`.
- `posted_at` ← `publishedAt`.
- `work_mode` ← `workplaceType` (`Remote`, `Hybrid`, `OnSite`). Do **not** use
  `isRemote`: at Ramp it is `true` for all 140 hybrid jobs.
- Country ← `address.postalAddress.addressCountry` (e.g. `USA`); more in
  `secondaryLocations`.
- Salary ← `compensation.compensationTierSummary`, e.g.
  `$211.4K – $290.6K • Offers Equity`.

### workable

**Changed 2026-12-03:** use Workable's all-company search instead of
per-company calls, so no company list is needed:
`GET https://jobs.workable.com/api/v1/jobs?query={q}&location=United%20States&workplace=remote`
→ `{totalSize, nextPageToken, jobs}`, 20 per page, next page with
`&pageToken={nextPageToken}` (tested). Each job has `id` (UUID), `title`,
`url` (`jobs.workable.com/view/…`), `created`, `updated`, `workplace`,
`location`, `locations[]`, `employmentType`, `description` (HTML) and
`company {id, title, website, url}`. Not in Workable's public docs → may
**City copies:** the search lists one role once per office city, each with
its own id. Jobs with the same company, title and posted date become one row:
the smallest id is kept (stable from run to run) and the cities are joined
with ` / `. Counted in `last_counts` as `city copies merged N`.
change without notice. `job_id`: `wk-{id}` (the search's UUID). The search
never gives the company's `apply.workable.com/{acct}/j/{shortcode}` link
(tested 2026-12-03: no shortcode, `linkoutUrl` empty), so these jobs match
other sites' copies only by company + title in the merger. The per-account notes below
stay as a fallback.

- `POST https://apply.workable.com/api/v3/accounts/{account}/jobs` with body
  `{}` → `{results, total, nextPage}`. Next page: **verify** how `nextPage` is
  sent back (expected: body `{"token": nextPage}`).
- `job_id`: `wka-{shortcode}` (different prefix from the search's UUID ids; only if this per-account path is ever used).
- `job_url` = `https://apply.workable.com/{account}/j/{shortcode}/` (**verify**).
- `posted_at` ← `published`; `work_mode` ← `workplace` (`remote`, `hybrid`,
  `on_site` — **verify** spelling); country ← `location.countryCode`, plus
  `locations[]`.
- No description in the list → `flags` and `stack` use the title only (v1).
  Fetching each job's detail is a later option.

### smartrecruiters

- `GET https://api.smartrecruiters.com/v1/companies/{company}/postings?limit=100&offset=N`
  → `{content, totalFound, offset, limit}`; page until `offset ≥ totalFound`.
- Company id is case-sensitive and must be exact; a wrong one returns an empty
  body (seen with `Visa`) → company error.
- `job_id`: `sr-{id}`; `title` ← `name`; `company` ← `company.name`.
- `job_url` = `https://jobs.smartrecruiters.com/{company}/{id}` (**verify**).
- `posted_at` ← `releasedDate`; `work_mode` from `location.remote` /
  `location.hybrid`; country ← `location.country` (lowercase ISO, e.g. `pl`).
- No description in the list (same as workable).

## Job boards

### remoteok

- Text fields come double-encoded (UTF-8 read as Latin-1, e.g. `â\x80\x93` for `–`);
  the adapter repairs them when the repaired text decodes cleanly.
- `GET https://remoteok.com/api` → array; **element 0 is a legal notice**,
  jobs follow. Returns the latest ~100 jobs (on 2026-12-02: about 5 days' worth).
- Terms (in the response): link back to the Remote OK URL and name Remote OK as
  the source; don't use their logo. → `job_url` is always the Remote OK URL
  and `job_site` is `remoteok`.
- `job_id`: `rok-{id}`. `title` ← `position`; `company` ← `company`.
- `apply_links` ← `apply_url` (a Remote OK page, not the company's form).
- `posted_at` ← `date`; all jobs remote; location ← `location` text
  (`US Only`, `Worldwide`, …); salary from `salary_min`/`salary_max` (0 = none).
- Description ← `description` (HTML).

### remotive

- `GET https://remotive.com/api/remote-jobs?category=software-development` (16 jobs on
  2026-12-02; the category is ignored by the free feed).
- Terms (in the response): link back and name Remotive; jobs are **delayed 24
  hours**; "you only need to GET … a couple of times a day (we advise max. 4
  times a day)". → this site gets `source.min_interval_hours: 5` (a value equal to the 6 h
  schedule would skip every run GitHub starts late).
- `job_id`: `rmt-{id}`; `title`, `company_name`, `url`, `publication_date`
  (no time zone → treat as UTC), `candidate_required_location` text
  (`Worldwide`, `USA`, …), `salary` text, `job_type` (`full_time`,
  `contract`, …), `description` (HTML).

### himalayas

- The browse feed `GET https://himalayas.app/jobs/api` returns at most **20 jobs
  per call** and ~120,000 jobs in total (about 20 new every 12 minutes) — too
  big to page through.
- Use search instead: `GET https://himalayas.app/jobs/api/search?q={keyword}&country=US`
  (returns 200 with `jobs`). Which other search parameters exist: **verify**.
  Keywords come from `source.queries` in the criteria.
- Paging: `?cursor={nextCursor}` (the response says offset is deprecated).
- `job_id`: `him-` + first 12 hex of SHA-1 of the normalized `guid` (the job's
  URL; there is no numeric id). **Verify** the `guid` stays the same when a
  job's title is edited; if not, find a stabler key before building this
  source.
- `apply_links` ← `applicationLink` with `utm_source` removed.
- `posted_at` ← `pubDate` (Unix seconds); country ← `locationRestrictions[]`
  (empty = anywhere); `seniority[]`, `minSalary`/`maxSalary`/`currency`,
  `employmentType`.

## Source options (`criteria.source`)

| Site | Key | Meaning | Default |
|---|---|---|---|
| any | `min_interval_hours` | Skip this site if its `last_run_at` is more recent than this | `0` (`5` for remotive) |
| remotive | `category` | API category. The free feed currently ignores it and returns ~16 jobs from all categories (tested 2026-12-04); the title filter does the work | `software-development` |
| workable | `queries` | Search terms, one paged search each (results are sorted by relevance, not date, so every page is read) | `["software engineer", "software developer", "full stack", "backend", "frontend"]` |
| workable | `max_pages` | Page cap per search (20 jobs a page); hitting it is reported in `last_counts` as `cap hit` | `20` |
| himalayas | `queries` | Search keywords, one call each | `["software engineer"]` |
| himalayas | `max_pages` | Pages per query | `5` |
| ATS sites | `poll_budget_per_run` | Company polls per run, shared by greenhouse/lever/ashby ([company-discovery.md](company-discovery.md) §4.2) | `2500` |
