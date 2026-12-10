# golangcafe (Golang Cafe)

| | |
|---|---|
| Status | researched 2026-12-10 — verdict: **NO** (blocked) |
| Method | none: Vercel Security Checkpoint |
| Company list needed | no |

## What the site is

A niche board for Go jobs, many remote. Small volume, Go-only.

**Unique value vs our sources:** low. Go roles at companies that mostly post
on Greenhouse / Lever / Ashby, which we read directly.

## Access

- `robots.txt` and the home page with our user agent: both **429** with the
  "Vercel Security Checkpoint" page (`x-vercel-mitigated: challenge`).
  Probing stopped after these 2 requests. robots.txt and terms could not be
  read.

## How it would be fetched

Not designed: every path is behind the challenge.

## Risks and solutions

Getting past the challenge would be a workaround. None tried.

## Plan

None. Recheck once a quarter with one plain request; if open, look for an
RSS feed (the site has offered one in the past) and the terms.

## References

| Link | What | Checked |
|---|---|---|
| <https://golang.cafe/robots.txt> | 429 Vercel challenge | 2026-12-10 |
| <https://golang.cafe/> | 429 Vercel challenge | 2026-12-10 |
