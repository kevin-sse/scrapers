# welcometothejungle (Welcome to the Jungle, includes Otta)

| | |
|---|---|
| Status | researched 2026-12-10 — verdict: **NO** (search disallowed in robots, list needs JS, job pages return 403 to our reader, terms forbid scraping) |
| Method | none |
| Company list needed | — |

## What the site is

A European-born startup and scale-up job board that absorbed Otta. It lists
many US jobs: of 10,000 URLs in one job sitemap file, 3,333 were English
pages and about a third of those had engineering or remote-sounding titles
(Anthropic, Plaid, Toast, Perplexity, Candid Health, Klaviyo). Nine such
files exist, so roughly 90,000 jobs in all.

Unique value: medium on paper (good startup coverage), but the companies are
mostly on Greenhouse, Lever or Ashby, which we read directly. If the owner
wants anything from it, the **job sitemaps are the only allowed path**, and
they would serve as a **company-discovery** list (company slug from the URL),
not a jobs feed.

## Access

- `robots.txt`:

  ```
  User-agent : *
  disallow: */jobs?query=*
  Disallow: /*?
  ```

  Every URL with a query string is disallowed, so search and filtered lists
  are out. Paths without `?` are allowed, including job pages
  (`/en/companies/{company}/jobs/{slug}`) and the sitemaps.
- Sitemaps (allowed): `/sitemaps/index.xml.gz` lists
  `job-listings.0..8.xml.gz` (10,000 job URLs each, with `lastmod`; most
  `lastmod` within the last week), `company-profiles.0..2`, and SEO landing
  pages (`seo-jobs.0` held only French `/fr/pages/emploi-*` pages; no English
  landing pages found).
- `/en/jobs` (no query) returns 200, but **no jobs in the HTML**: the list
  loads in the browser (Next.js). No JSON-LD and no embedded job data.
- **Job page blocked**: `GET /en/companies/toast/jobs/staff-software-engineer-voice-ai-platform_us_tz24x3m3`
  returned **HTTP 403 from CloudFront** ("Request blocked."). Probing
  stopped there (D36).
- Terms (<https://www.welcometothejungle.com/en/pages/terms>, §10): users may
  not "Develop, support, or use any software, device, script, robot, or any
  other means or process ... to web “scrape” the Website or Services."; "we
  grant the operators of public search engines revocable permission to use
  spiders to copy materials from the Website."
- Login: not needed to browse.

## Why no fetch plan

The list needs JavaScript and its query URLs are disallowed; job pages are
blocked for our reader; the terms forbid scraping. A browser would not help
(D37: browser only when a site needs JS **and** allows reading).

The only reachable data is the sitemap URLs (company slug, job slug, city,
`lastmod`). That gives no title, remote flag or apply link, so it is not a
jobs source. Using it as a company-discovery list is possible but is still
scraping under §10, so it would be an owner decision.

## Plan

- Adapter type: **none**. Optional, owner's call: a weekly discovery
  read of the job sitemaps for company slugs (effort S).

## References

| Link | What | Checked |
|---|---|---|
| <https://www.welcometothejungle.com/robots.txt> | `Disallow: /*?` | 2026-12-10 |
| <https://www.welcometothejungle.com/sitemaps/index.xml.gz> | 9 job-listing sitemaps | 2026-12-10 |
| <https://www.welcometothejungle.com/en/jobs> | 200, no jobs in HTML | 2026-12-10 |
| job page (Toast, above) | 403 CloudFront | 2026-12-10 |
| <https://www.welcometothejungle.com/en/pages/terms> | §10 no scraping | 2026-12-10 |
