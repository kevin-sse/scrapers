# blind (Blind job board)

| | |
|---|---|
| Status | researched 2026-12-10 — verdict: **NO** (no jobs in the page; data only through the site's own app API; terms forbid scraping) |
| Method | none usable |
| Company list needed | — |

## What the site is

Blind (Teamblind) is an anonymous professional community; `/jobs` is its
job board with filters (date posted, location, "Remote Only", salary,
company).

## Access

- **robots.txt** (`User-agent: *`): `/jobs` allowed (disallows `/search/`,
  `/user/history`, blog admin paths). It blocks AI crawlers by name
  (GPTBot, CCBot, ClaudeBot, anthropic-ai, Google-Extended, Bytespider: `Disallow: /`).
- **Terms** (<https://us.teamblind.com/setting/term>): prohibited:
  "Crawling, scraping, data mining, data extracting, duplicating, copying,
  selling, or reselling any part or all of the Service or Content within
  the Service without explicit permission from Teamblind".
- **Bot protection seen:** none. `/jobs` → 200; `/terms-of-use` and
  `/terms` → 404.
- **Login:** not needed to open the page.

## Why NO

The server-rendered `/jobs` page has the filter bar and "Select a job to
get started" but no job records (no JSON-LD, no job data in the page
payload). Jobs load in the browser from the site's internal API, which is
out of bounds. Terms forbid scraping as well.

## References

| Link | What | Checked |
|---|---|---|
| <https://www.teamblind.com/robots.txt> | `/jobs` allowed; AI bots blocked by name | 2026-12-10 |
| <https://us.teamblind.com/setting/term> | crawling/scraping prohibited | 2026-12-10 |
| <https://www.teamblind.com/jobs> | no jobs in HTML | 2026-12-10 |
