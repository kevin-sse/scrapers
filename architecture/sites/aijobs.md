# aijobs (AI Jobs, now foorilla)

| | |
|---|---|
| Status | researched 2026-12-10 — verdict: **NO** (jobs only via paid API or browser-only partials) |
| Method | none |
| Company list needed | no |

## What the site is

`aijobs.net` now redirects (301) to `https://foorilla.com/`, "the
intelligence workspace for coders, builders, hackers and makers": jobs plus
media, papers, repos, compute prices and venture rounds. Jobs live under
`/hiring/`.

**Unique value vs our sources:** unknown; the job list could not be read.
AI/ML roles at the same companies are mostly on Greenhouse / Lever / Ashby.

## Access

- **robots.txt** (<https://foorilla.com/robots.txt>, `User-agent: *`):
  `Allow: /`; disallows `/hiring/companies/`, `/hiring/jobs/*/apply/`,
  `/account/`, filter and export paths; `Allow: /api/llms.txt`.
- **Terms**: `GET /terms/` returns the page shell only; the text loads by
  htmx into a modal. Not read.
- **API** (<https://foorilla.com/api/llms.txt>): "Data endpoints require an
  API key"; "PRO+ provides full API data and filtering"; it says "Prefer
  stable list endpoints over scraping HTML pages." The key is a paid account
  feature. Not used.
- **Pages**: `/hiring/` and `/hiring/jobs/` return the same shell (31 KB)
  with no jobs; the list loads by htmx requests the browser makes.
- **Bot protection seen:** none (Cloudflare on aijobs.net, nginx on
  foorilla). 7 requests, all 200.
- **Login:** none to browse; API needs a paid plan.

## How it would be fetched

Not designed: no plain-HTML jobs, no feed found, API is paid.

## Risks and solutions

Reading the htmx partials would mean copying browser-only request headers
(not allowed). The paid API is the only clean route.

## Plan

None. If the owner buys PRO+, `GET /api/v1/hiring/job/` with
`updated_since` would be a clean adapter (effort S).

## References

| Link | What | Checked |
|---|---|---|
| <https://aijobs.net/> | 301 → foorilla.com | 2026-12-10 |
| <https://foorilla.com/robots.txt> | `/hiring/` allowed | 2026-12-10 |
| <https://foorilla.com/api/llms.txt> | API needs key, PRO+ | 2026-12-10 |
| <https://foorilla.com/hiring/jobs/> | shell only, no jobs | 2026-12-10 |
