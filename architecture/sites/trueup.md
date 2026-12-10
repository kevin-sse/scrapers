# trueup (TrueUp)

| | |
|---|---|
| Status | researched 2026-12-10 — verdict: **NO** (Cloudflare bot challenge; job pages members-only) |
| Method | none |
| Company list needed | — |

## What the site is

A tech job and company tracker focused on larger tech companies and
well-funded startups. Its jobs come from those companies' career pages,
which we mostly read already through Greenhouse, Lever and Ashby.

## Access

- **Bot protection:** `https://www.trueup.io/remote` → **403**, Cloudflare
  "Just a moment… Enable JavaScript and cookies to continue" challenge.
  Probing stopped (D36). The registry's 2026-12-03 note ("home 200,
  page-json") no longer holds.
- **robots.txt** (200): `*` allows `/` but `Disallow: /job/` with the comment
  "Single-job pages are members-only, so crawlers only see the member wall."
  Named AI crawlers (`ClaudeBot`, `GPTBot`, …) may read only hub pages.
- **Login:** single job pages need membership.
- **Terms:** `https://www.trueup.io/terms` — our reader's connection was
  closed; not read.

## Risks and solutions

Nothing to build. Add any TrueUp companies we lack to the company board lists.

## Plan

- Adapter: **none**.

## References

| Link | What | Checked |
|---|---|---|
| <https://www.trueup.io/remote> | 403 Cloudflare challenge | 2026-12-10 |
| <https://www.trueup.io/robots.txt> | `/job/` disallowed, members-only | 2026-12-10 |
| <https://www.trueup.io/terms> | not readable (connection closed) | 2026-12-10 |
