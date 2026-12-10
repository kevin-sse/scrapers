# chicagoventures (Chicago Ventures portfolio jobs)

| | |
|---|---|
| Status | researched 2026-12-10 — verdict: **SKIP** for discovery: its ~8 companies link to custom career pages, Gem and Rippling, none of which we read |
| Method | plain HTTP; Webflow CMS list rendered in the HTML, 100 jobs a page, `?80fa4096_page=N` |
| `job_id` | none needed (not a job source) |
| Company list needed | no |

## What the site is

The jobs page of Chicago Ventures, a Chicago seed VC, built on **Webflow**
(a CMS list, not Getro or Consider). On 2026-12-10 it listed **403 jobs**
(4 pages of 100 plus 3) at only ~8 companies: G2 (44 on page 1), Havenly
(32), Entegrata, Greenlite, Aeropay, Zen Business, Annie, Andros. The list is
sorted by company name, not date, and has no posted date.

## Access

- **robots.txt**: only a `Sitemap:` line, no rules. Everything allowed.
- **Terms:** no terms-of-use page linked from the site or listed in its
  sitemap (109 URLs: home, team, companies, jobs, search, `/company/*`,
  posts). Nothing found on automated access.
- **Bot protection seen:** none. 4 requests → 200.
- **Login:** not needed.

## How it would be fetched

```
GET https://www.chicagoventures.com/jobs                    (page 1 of 5)
GET https://www.chicagoventures.com/jobs?80fa4096_page=5    (last page)
```

- Each item (`div.w-dyn-item`): apply link (`a.project-index-link` href),
  title (`h4`), company (`[fs-cmssort-field=company]`), location text
  (`.project-index-client`). `.w-page-count` says `1 / 5`.
- Apply links point straight at the ATS: `jobs.ashbyhq.com/greenlitecareers`,
  `job-boards.greenhouse.io/zenbusiness`, G2 via
  `company.g2.com/careers/open-positions?ashby_jid=…` (an Ashby board),
  `ats.rippling.com/havenlybrands` and `/entegrata`, `jobs.gem.com/aeropay`.
- Remote/US: location text only (`Remote (US)`, `Remote (United States or
  Canada)`). Page 1 had ~5 remote-US software roles, nearly all at G2.
- No dates, so new-per-day cannot be measured; the board is a mirror of a
  handful of company boards.

## Risks and solutions

| Risk | Handling |
|---|---|
| Only ~8 companies; jobs duplicate their own ATS boards | Use once for discovery: add G2, Greenlite, Zen Business boards to `_companies`; skip Rippling/Gem (not supported ATS) |
| Webflow pagination key `80fa4096_page` can change on redesign | Not scheduled, so no breakage |

## Plan

- No scraper. One-time discovery read: 5 pages, pull ATS board names from
  apply links. Effort: **XS**.

Fixture: `tests/fixtures/chicagoventures.html` — 5 items trimmed from
`https://www.chicagoventures.com/jobs` (page 1).

## References

| Link | What | Checked |
|---|---|---|
| <https://www.chicagoventures.com/robots.txt> | sitemap line only, no rules | 2026-12-10 |
| <https://www.chicagoventures.com/sitemap.xml> | 109 URLs, no terms page | 2026-12-10 |
| <https://www.chicagoventures.com/jobs> | 100 jobs, `1 / 5` pages | 2026-12-10 |
| <https://www.chicagoventures.com/jobs?80fa4096_page=5> | last page, 3 jobs | 2026-12-10 |
