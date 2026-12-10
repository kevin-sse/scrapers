# getro (Getro-hosted VC portfolio job boards)

| | |
|---|---|
| Status | researched 2026-12-10 — **OWNER**: data reachable in page HTML, but Getro's terms forbid scraping any job board it operates |
| Method | plain HTTP; a filtered `/jobs` page embeds 20 jobs as JSON (`__NEXT_DATA__` → `props.pageProps.initialState.jobs.found`) |
| `job_id` | `getro-` + the job's `id` (integer, shared across all Getro boards) |
| Company list needed | no; board hosts are adapter options |
| Boards | Accel, General Catalyst, Insight Partners, Khosla Ventures, Lerer Hippeau, LLR Partners |

## What the site is

Getro is a SaaS that runs job boards for VC firms. Each board lists jobs
that Getro collects from its portfolio companies' career pages and ATS
boards. All boards share one page format and one filter vocabulary, so one
adapter with the board host as an option covers them all.

## Per-board results

Filter used: `?job_functions=Software%20Engineering&searchable_locations=Remote`
(newest first; every embedded job had `workMode: "remote"`).

| Board | Host | robots.txt | Remote SWE total | Jobs embedded | Reaches back to | Interval |
|---|---|---|---|---|---|---|
| Accel | jobs.accel.com | `Allow: /`, `Crawl-delay: 1` | 580 | 20 | 2026-12-08 18:23 (~42 h) | 6 h |
| General Catalyst | jobs.generalcatalyst.com | `Allow: /`, `Crawl-delay: 1` | 352 | 20 | 2026-12-08 14:34 (~46 h) | 6 h |
| Insight Partners | jobs.insightpartners.com | `Allow: /`, `Crawl-delay: 1` | 260 | 20 | 2026-12-04 12:25 (~6 days) | 24 h |
| Khosla Ventures | jobs.khoslaventures.com | `Allow: /`, `Crawl-delay: 1` | 136 | 20 | 2026-11-24 11:24 (~16 days) | 24 h |
| Lerer Hippeau | jobs.lererhippeau.com (`/` redirects to `/jobs`) | `Allow: /`, `Crawl-delay: 1` | 51 | 20 | 2026-11-06 (~34 days) | 24 h |
| LLR Partners | portfoliojobs.llrpartners.com | `Allow: /`, `Crawl-delay: 1` | 7 | 7 (all) | 2026-08-20 | 24 h |

Unfiltered `/jobs` totals: GC 20,413; Insight 10,658; Khosla 5,602;
Lerer 2,073; LLR 788. Accel's unfiltered `/jobs` embedded **0** jobs
(`total: 0`), but its filtered URL embedded 20 as normal; always fetch a
filtered URL.

## Access

- **robots.txt** (all six boards): `User-agent: *`, `Allow: /`,
  `Crawl-delay: 1`, sitemap at `/sitemap.xml`. `www.getro.com/robots.txt`
  only disallows `/thank-you`.
- **Getro terms** (<https://www.getro.com/terms>, Version 3.1, last updated
  June 2025) cover "any job board operated by Getro". Under "Permitted use of
  the Services": "You represent, undertake, and agree that you will not use
  the Services or interact with the Services in a manner that: … “Crawls,”
  “scrapes,” or “spiders” any page, data, or portion of or relating to the
  Services or Content (through use of manual or automated means)". No public
  feed is offered (GetroAPI is a paid customer API).
- **Board-owner terms** (linked in each board footer):
  - Insight (<https://www.insightpartners.com/terms-of-use/>): "You may not
    access, monitor, or copy any content or information on the Service using
    any robot, spider, scraper, web crawler, or other automated means or any
    similar manual process."
  - General Catalyst (<https://www.generalcatalyst.com/terms-and-conditions>):
    licence "solely for your own personal, noncommercial use"; "no part of the
    Sites may be copied, reproduced, distributed, republished, downloaded …".
    Scope names generalcatalyst.com and sister sites, not the job board.
  - Lerer Hippeau (<https://www.lererhippeau.com/legal>): licence "for
    personal, non-commercial transitory viewing only".
  - LLR (<https://www.llrpartners.com/legal/>): no automated-access clause found.
  - Accel, Khosla: footers link only a privacy policy.
- **Bot protection seen:** none. 20 requests to the six boards plus two
  Getro CDN script files → all 200.
- **Login:** not needed.
- **Search API:** not called (ruled out earlier). The page reads filters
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

## Risks and solutions

| Risk | Handling |
|---|---|
| Getro terms forbid crawling or scraping any Getro board | Owner decision needed (like Simplify): one public page per board per interval, stop if blocked |
| Only 20 jobs; Accel/GC fill that in under 2 days | 6 h polling on those two; `window_h` shows gaps |
| Job function tag is noisy | Title filter in code |
| Non-US remote jobs mixed in | Keep only US or location-free remote jobs |
| Accel unfiltered page embeds no jobs | Always use the filtered URL; 0 jobs on a filtered page → `changed` status |
| Page JSON changes | Missing `used_fields` → `changed` status and email |

## Plan

- Adapter: **page-json** (`__NEXT_DATA__`), one adapter, option
  `boards: [host, …]`. Effort: **S**.
- Done when: owner approves; one run reads 20 jobs per board (7 for LLR);
  only US-eligible remote SWE titles pass; `job_id` stable across runs and
  boards.
- Fixture: `tests/fixtures/getro.html` — from
  `https://jobs.khoslaventures.com/jobs?job_functions=Software%20Engineering&searchable_locations=Remote`
  (fetched 2026-12-10), trimmed to 5 jobs and a few `network` fields.

## References

| Link | What | Checked |
|---|---|---|
| <https://www.getro.com/terms> | platform terms, "Crawls, scrapes, or spiders" clause | 2026-12-10 |
| <https://www.getro.com/robots.txt> | disallows `/thank-you` only | 2026-12-10 |
| `https://{board}/robots.txt` (six boards) | `Allow: /`, `Crawl-delay: 1` | 2026-12-10 |
| <https://www.insightpartners.com/terms-of-use/> | robot/spider/scraper clause | 2026-12-10 |
| <https://www.generalcatalyst.com/terms-and-conditions> | personal, noncommercial licence | 2026-12-10 |
| <https://www.lererhippeau.com/legal> | personal, non-commercial viewing licence | 2026-12-10 |
| <https://www.llrpartners.com/legal/> | no automated-access clause | 2026-12-10 |
| `cdn.getro.com/.../pages/_app-*.js` | list of URL filter parameters | 2026-12-10 |
