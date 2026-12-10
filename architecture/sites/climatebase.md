# climatebase (Climatebase)

| | |
|---|---|
| Status | researched 2026-12-10 — verdict: **NO** (blocked) |
| Method | none: Cloudflare "Climatebase Security Check" |
| Company list needed | no |

## What the site is

The largest climate-tech job board: roles at climate and energy companies,
many startups, filterable by remote and job function.

**Unique value vs our sources:** medium. Mission-focused startups that
general boards miss, but most of them post through Greenhouse, Lever or
Ashby, which company discovery can reach instead.

## Access

- `https://climatebase.org/jobs` with our user agent: **403**, page title
  "Climatebase Security Check", Cloudflare challenge (`cf_chl`,
  `challenge-platform`), `noindex, nofollow`. Same as the 2026-12-03 probe.
  Probing stopped after one request (D36).
- `robots.txt` and terms (<https://climatebase.org/terms>): could not be
  read; WebFetch also got 403 on both.
- Login: not needed for browsers to view jobs.

## How it would be fetched

Not designed: every page, including `robots.txt`, is behind the challenge.

## Risks and solutions

Getting past the challenge would be a workaround (D36). Better path to the
same jobs: add climate companies to company discovery (their ATS boards are
public APIs).

## Plan

None. Recheck once a quarter with one plain request. Effort if it opens:
S–M (look for page JSON first).

## References

| Link | What | Checked |
|---|---|---|
| <https://climatebase.org/jobs> | 403 security check | 2026-12-10 |
| <https://climatebase.org/robots.txt>, <https://climatebase.org/terms> | 403 through WebFetch | 2026-12-10 |
| `merger/registry/job-sites.csv` | same 403 on 2026-12-03 | 2026-12-10 |
