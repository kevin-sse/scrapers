# teal (Teal job board)

| | |
|---|---|
| Status | researched 2026-12-10 — verdict: **NO** (Cloudflare 403 on the first page request) |
| Method | none |
| Company list needed | — |

## What the site is

Teal (tealhq.com) is a job-search tool (resume builder, job tracker) with
a public job board at `/jobs`, largely aggregated from other sources.

## Access

- **robots.txt:** `User-Agent: *` / `Allow: /`.
- **Page:** `GET https://www.tealhq.com/jobs` → **403**, "Attention
  Required! | Cloudflare" block page. Per our rules we stopped; the terms
  were not read.
- **Login:** unknown (blocked first).

## References

| Link | What | Checked |
|---|---|---|
| <https://www.tealhq.com/robots.txt> | `Allow: /` | 2026-12-10 |
| <https://www.tealhq.com/jobs> | 403 Cloudflare block | 2026-12-10 |
