# rubyonremote (Ruby On Remote)

| | |
|---|---|
| Status | researched 2026-12-10 — verdict: **NO** (blocked) |
| Method | none: Cloudflare challenge |
| Company list needed | no |

## What the site is

A niche board for remote Ruby / Rails jobs. Small volume, Ruby-only.

**Unique value vs our sources:** low. Few roles, and Ruby shops mostly post
on their own Greenhouse / Lever / Ashby boards or on WWR and Remotive.

## Access

- Home page with our user agent: **403**, Cloudflare "Just a moment..."
  challenge (`challenges.cloudflare.com`). Same as the 2026-12-03 probe.
  Probing stopped after one request (D36).
- `robots.txt` (read through WebFetch): all other crawlers allowed except
  `/admins/`, `/auth/`, `/payments/`, `/cdn-cgi/`, `/ahoy/visit`,
  `/webmcp/`, `/mcp`, `/oauth/`; it fully blocks a list of named bots
  (GPTBot, ClaudeBot, Amazonbot and others). Sitemap at
  `https://cdn.rubyonremote.com/sitemaps/sitemap.xml` (not fetched).
- Terms (<https://rubyonremote.com/terms>): could not be read; WebFetch also
  got 403.
- `/mcp` and `/webmcp/` suggest an MCP endpoint for AI agents; it is
  disallowed in `robots.txt` and was not called.

## How it would be fetched

Not designed: every page is behind the challenge.

## Risks and solutions

Getting past the challenge would be a workaround (D36). None tried.

## Plan

None. Recheck once a quarter with one plain request; if the challenge is
gone, look for an RSS feed or page JSON. Effort then: S.

## References

| Link | What | Checked |
|---|---|---|
| <https://rubyonremote.com/> | 403 Cloudflare challenge | 2026-12-10 |
| <https://rubyonremote.com/robots.txt> | robots (WebFetch) | 2026-12-10 |
| `merger/registry/job-sites.csv` | same 403 on 2026-12-03 | 2026-12-10 |
