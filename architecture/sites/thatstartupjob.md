# thatstartupjob (That Startup Job)

| | |
|---|---|
| Status | **live** 2026-12-10 as a **company-discovery source** (`tsj` finder in `discovery.py`, weekly with the `discovery` row); not a jobs adapter |
| Method | plain HTTP; list pages are server-rendered (Next.js app router), job cards in the HTML and in the page's `self.__next_f` data |
| `job_id` | `tsj-` + the site's 24-hex job id, unless the job's ATS id applies (D14) |
| Company list needed | no |

## What the site is

A job aggregator branded for startups. Jobs are copied from company ATS
boards: the probed job's `url` is
`https://job-boards.greenhouse.io/extrahopnetworks/jobs/6280152004`. Many
companies are not startups (ExtraHop, M3USA, Altarum), and roles are every
function, not only engineering.

- Volume: the "United States + remote" list showed **11 pages of 20 (~220
  jobs)**, all roles. The software-engineering share looked small (a few per
  page).
- Freshness: the job ids are MongoDB ObjectIds; their embedded timestamp
  (first 8 hex digits) was 2026-12-10 12:43–12:44 UTC for every job on the
  first page, probed at ~13:50 UTC. Jobs arrive in batches.
- Unique value: low. The apply links point at Greenhouse and other ATS boards
  we read directly. **Best use: company-discovery source** feeding
  `_companies` (see [company-discovery.md](../company-discovery.md)): each
  job gives an ATS link plus `companyUrl`.

## Access

- `robots.txt`: **none** (`/robots.txt` returns 404), so nothing is
  disallowed. `sitemap.xml` exists (pages and categories only, no job URLs).
- Terms: **no terms-of-use page found.** The footer links only
  `/privacy` and `/cookie-policy`; the privacy policy has no sentence about
  scraping, crawling or automated access (checked 2026-12-10).
- Bot protection: none seen. Plain requests with our user agent got 200.
  Responses were slow (3–10 s per page).
- Login: none needed to see lists, job pages or apply links.

## How it would be fetched

- List (US, remote): `GET https://www.thatstartupjob.com/list?f=<base64>`
  where `f` is base64 of a query string, e.g.
  `loc=united states&wmrem=1` →
  `list?f=bG9jPXVuaXRlZCBzdGF0ZXMmd21yZW09MQ%3D%3D`. Other entry points:
  `/sub/remote-jobs`, `/sub/frontend-developer-remote-jobs`,
  `/search-by-title/...`.
- Paging: 20 per page; the page data carries `{"totalPages":11,"page":1}`.
  The page number goes **outside** the filter: `list?f=<base64>&page=2`
  (checked 2026-12-10; `page=2` inside `f` returns page 1).
- Job page: `GET /job/{id}/{slug}`. Its page data holds a `job` object:
  `id, url (company ATS posting), title, company, companyId, compensation
  {salary {from, to, currency}}, benefits, locations, models (e.g. "wmrem" =
  remote), types, tags, content, deleted, companyDescription`.
- List cards hold: job id and slug, title, company name, `companyUrl`
  (company website), a "Remote" label, salary text. The **ATS apply link is
  only on the job page**, so getting it costs one request per job.
- Posted date: none shown; use the ObjectId timestamp (time the site added
  the job).
- Remote/US: the `f` filter (`loc=united states`, `wmrem=1`); `locations`
  was empty for the remote job probed.
- No JSON-LD `JobPosting`, no RSS, no API.
- Suggested interval: 24 h (batches, low share of SWE jobs).

## Risks and solutions

| Risk | Solution |
|---|---|
| Paging parameter unknown | Read it from the pagination JS once; if paging needs client JS only, read page 1 daily |
| Apply link needs one request per job | Only open job pages whose title passes `title_include`; cap per run |
| Mostly duplicates of ATS jobs we already read | Use as a discovery source: send ATS links to `_companies` instead of publishing jobs |
| RSC page format (`self.__next_f`) changes | `used_fields` check fails the run visibly |
| Slow pages (up to 10 s) | Keep the 30 s timeout; few pages per run |

## Plan

- Adapter type: **discovery-source** (preferred), or html/page-json jobs
  adapter.
- Effort: **S** as a discovery source (list pages + job pages for SWE titles,
  extract ATS links); **M** as a jobs adapter.
- Done when: a run reads the US-remote list, opens SWE-title job pages,
  yields ATS links that `discovery.py` classifies, and records `window_h`
  from the ObjectId timestamps.

## References

| Link | What | Checked |
|---|---|---|
| <https://www.thatstartupjob.com/robots.txt> | 404, no rules | 2026-12-10 |
| <https://www.thatstartupjob.com/privacy> | privacy policy; no terms page linked | 2026-12-10 |
| <https://www.thatstartupjob.com/sitemap.xml> | pages and categories only | 2026-12-10 |
| <https://www.thatstartupjob.com/list?f=bG9jPXVuaXRlZCBzdGF0ZXMmd21yZW09MQ%3D%3D> | US remote list, 11 pages | 2026-12-10 |
