# f6s (F6S Jobs)

| | |
|---|---|
| Status | researched 2026-12-10 — **NO**: bot challenge on the jobs page |
| Method | none |

## What the site is

F6S is a startup network (accelerators, deals, jobs). `/jobs` lists startup
jobs worldwide.

## Access

- **robots.txt** (25 KB): one group for named search bots and `*`. It
  disallows country-specific pages for sanctioned/high-risk countries
  (`/jobs/*jobs-in-<country>*`, `/accelerators/*<country>*` …); `/jobs`
  itself is not disallowed.
- **Bot protection:** `GET https://www.f6s.com/jobs` returned **HTTP 405**
  with a "Checking your browser" page (`<meta name="captcha-challenge"
  content="1">`). That is a challenge page, so requests stopped there.
- Terms not checked (no further requests to the host).

## Plan

Drop. Reading it would need a browser to pass the challenge, which is out of
bounds.

## References

| Link | What | Checked |
|---|---|---|
| <https://www.f6s.com/robots.txt> | `/jobs` not disallowed; country pages are | 2026-12-10 |
| <https://www.f6s.com/jobs> | 405 + "Checking your browser" challenge | 2026-12-10 |
