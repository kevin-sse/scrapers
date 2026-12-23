# wearedistributed (We Are Distributed)

| | |
|---|---|
| Status | researched 2026-12-10 — verdict: **NO** |
| Method | none. Jobs load in the browser from `/job/feed.json`, which answers our plain request with `403 {"error":"forbidden"}`; the list pages carry no jobs in their HTML |
| Company list needed | no |

## What the site is

A remote-work career platform (Webflow site plus `app.` / `ats.` subdomains)
claiming 20,000+ live listings at 1,500+ employers. It says "every role comes
from the employer's own careers page", so it is an aggregator of company ATS
boards. Its focus is work-from-anywhere and non-US candidates ("'Remote (US
only)' is not remote"); the job category pages in its nav skip engineering
(customer support, data, finance, HR, marketing, operations, people ops),
though `/jobs/backend-engineer` exists.

**Unique value vs our sources:** low. Roles come from employer ATS pages we
already read through Greenhouse, Lever, Ashby and the aggregators, and the
board is built for people outside the US.

## Access

- Login: not needed to browse; a free account adds tracking features.

## How it would be fetched (findings)

- `/jobs`, `/remote-jobs/namer`, `/jobs/backend-engineer`: 200, server HTML
  with the board's shell only ("0 of 0 roles"). No `JobPosting` JSON-LD,
  no page JSON.
- `https://ats.wearedistributed.org/webflow-jobs-board.js` fills the board
  from `fetch('/job/feed.json')` (columnar JSON: `fields`, `rows`,
  `generatedAt`), falling back to crawling `/jobs-index?<page>=N`.
- Undocumented `GET /job/feed.json`, tested once: **403**
  `{"error":"forbidden"}`. `GET /jobs-index`: **404**.
- `sitemap.xml`: 815 URLs, none of them single job pages.

## Risks and solutions

- The feed refuses plain requests.

## Plan

None. Revisit only if the site publishes a feed or API. Effort if it did: S.

## References

| Link | What | Checked |
|---|---|---|
| <https://wearedistributed.org/jobs> | board shell, JS-filled | 2026-12-10 |
| <https://ats.wearedistributed.org/webflow-jobs-board.js?v=1> | board script, names `/job/feed.json` | 2026-12-10 |
| <https://wearedistributed.org/job/feed.json> | 403 forbidden | 2026-12-10 |
