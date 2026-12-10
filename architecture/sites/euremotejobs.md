# euremotejobs (EU Remote Jobs)

| | |
|---|---|
| Status | researched 2026-12-10 — verdict: **SKIP** (Europe-focused; job feed disabled; terms forbid automated access) |
| Method | none. The WP Job Manager feed `/?feed=job_feed` answers **401** "Not available."; only server HTML job cards remain |
| Company list needed | — |

## What the site is

A WordPress (WP Job Manager) remote job board for people in Europe. The home
page lists 60 job cards with a location line; of the first 40, 3 say only
"US", 2 include the US ("Europe, US", "… North America"), the rest are UK,
EU countries, EMEA, LATAM or India. Most engineering roles also appear on
the employers' Greenhouse/Lever/Ashby boards (GitLab, Sourcegraph, Nebius).

**Unique value vs our sources:** very low for remote US software jobs.

## Access

- **robots.txt:** `*` allowed except `/wp-admin/` and every search filter
  query (`?search_region`, `?search_keywords`, `?search_category`, …), so
  filtered list URLs are off-limits. Sitemaps: `/sitemap.xml`,
  `/sitemap.rss`.
- **Terms** (<https://euremotejobs.com/tos/>, section 10 "Prohibited
  Activities"): "You are expressly prohibited from: … Using any automated
  systems including but not limited to robots, spiders, scrapers, crawlers,
  data mining tools, APIs, or other automated devices or manual processes to
  monitor, extract, or copy content from our platform"; also "We actively
  monitor for unauthorized use and reserve the right to take technical
  measures to prevent scraping".
- **Bot protection seen:** none (home and terms 200).
- **Login:** not needed to browse.

## How it would be fetched (findings)

- `GET https://euremotejobs.com/?feed=job_feed` → **401** WordPress error
  "Not available." (the job RSS is switched off). `/feed/` is the blog feed.
- Home page HTML has job cards (`job-card`, `meta-location`): title,
  company, location, type, level, category, age. No JSON.
- Matching volume: a few US-eligible software jobs a week at most.

## Risks and solutions

Nothing to build.

## Plan

None.

## References

| Link | What | Checked |
|---|---|---|
| <https://euremotejobs.com/robots.txt> | search filter queries disallowed | 2026-12-10 |
| <https://euremotejobs.com/tos/> | section 10 prohibits automated access | 2026-12-10 |
| <https://euremotejobs.com/?feed=job_feed> | 401 "Not available." | 2026-12-10 |
| <https://euremotejobs.com/> | 60 job cards, mostly Europe | 2026-12-10 |
