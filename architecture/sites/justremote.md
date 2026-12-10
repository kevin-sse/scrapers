# justremote (JustRemote)

| | |
|---|---|
| Status | researched 2026-12-10 — verdict: **SKIP** (about 3 jobs a day, few software) |
| Method | page JSON `window.__PRELOADED_STATE__` → `jobsState.entity.all` on `https://justremote.co/remote-developer-jobs` |
| Company list needed | no |

## What the site is

A remote job board (Superbrnds Ltd) with paid listings ($189 / 30 days). Its
US-focused sister site is Workster.

**Unique value vs our sources:** very low. The page's 85 jobs covered a
month (2026-11-10 → 2026-12-10, ~3 a day); 13 were developer or devops, all
at companies on boards we read (LaunchDarkly, Kraken, GitLab, Twilio).

## Access

- **robots.txt** (`User-agent: *`): disallows `/favourite-remote-jobs`,
  `/thank-you`, `/subscribed`, `/l/*`, `/a/*`. Category pages allowed.
- **Terms** (<https://justremote.co/terms>, updated 2020-01-05): no clause
  on bots, scraping or automated access.
- **Bot protection seen:** none (Heroku). 4 requests, all 200.
- **Login:** none.

## How it would be fetched (findings)

- `/remote-developer-jobs` embeds `window.__PRELOADED_STATE__` JSON. The
  list at `jobsState.entity.all` (85 jobs, all categories) has `id, title,
  company_name, job_type, date` ("10 Dec", no year), `category, href,
  remote_type` ("Fully Remote"), `job_country, location_restrictions`
  (e.g. `["United States"]`).
- Matching jobs/day: well under 1.

## Risks and solutions

Not worth an adapter.

## Plan

None. Revisit only if volume grows.

## References

| Link | What | Checked |
|---|---|---|
| <https://justremote.co/robots.txt> | category pages allowed | 2026-12-10 |
| <https://justremote.co/terms> | no automated-access clause | 2026-12-10 |
| <https://justremote.co/remote-developer-jobs> | 85 jobs in page JSON, ~1 month | 2026-12-10 |
