# cryptojobslist (CryptoJobsList)

| | |
|---|---|
| Status | researched 2026-12-10 — verdict: **NO** (blocked) |
| Method | none: Cloudflare challenge |
| Company list needed | no |

## What the site is

A crypto / web3 job board. Many roles are remote, but they are
crypto-specific and often worldwide or non-US.

**Unique value vs our sources:** some crypto startups we don't list, but we
cannot read the site.

## Access

- **robots.txt** (200): `User-agent: *` `Allow: /`; disallows `/api/` (except
  `/api/og/`), `/jobs/redirect/`, account pages and `utm_`/`ref=` URLs.
  Training crawlers (GPTBot, ClaudeBot, CCBot, …) are fully blocked; SEO
  bots are blocked. Sitemaps include `sitemap-jobs.xml` (not fetched).
- **Home page** with our user agent: **403**, Cloudflare "Just a moment..."
  challenge page. Probing stopped there.
- **Terms:** not read (the site is behind the challenge).

## How it would be fetched

Not designed.

## Risks and solutions

Getting past the challenge would be a workaround. None tried.

## Plan

None. Recheck once a quarter with one plain request.

## References

| Link | What | Checked |
|---|---|---|
| <https://cryptojobslist.com/robots.txt> | robots, 200 | 2026-12-10 |
| <https://cryptojobslist.com/> | 403 Cloudflare challenge | 2026-12-10 |
