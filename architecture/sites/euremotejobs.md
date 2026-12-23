# euremotejobs (EU Remote Jobs)

| | |
|---|---|
| Status | researched 2026-12-10 — verdict: **SKIP** (Europe-focused; job feed disabled) |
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
| <https://euremotejobs.com/?feed=job_feed> | 401 "Not available." | 2026-12-10 |
| <https://euremotejobs.com/> | 60 job cards, mostly Europe | 2026-12-10 |
