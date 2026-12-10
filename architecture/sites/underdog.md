# underdog (Underdog.io)

| | |
|---|---|
| Status | researched 2026-12-10 — verdict: **NO** (no job data in the pages; roles load from a widget API; company names hidden until you apply through an account; terms forbid scraping) |
| Method | none usable |
| Company list needed | — |

## What the site is

A curated hiring marketplace for startups (NYC, SF, remote). Candidates
apply once, get vetted, and companies request intros. Its public pages
say "Company names on Underdog roles stay confidential until you apply."

## Access

- **robots.txt:** only a `Sitemap:` line; nothing disallowed.
- **Terms** (<https://underdog.io/terms>, effective September 10, 2020):
  "(e) you shall not use any manual or automated software, devices or
  other processes (including, but not limited to, spiders, robots,
  scrapers, crawlers, avatars, data mining tools or the like) to “scrape”
  or download data from any web pages contained in the Website (except
  that we grant the operators of public search engines revocable
  permission …)".
- **Bot protection seen:** none. 4 requests → 200.
- **Login:** an approved candidate account is needed to see companies and
  apply.

## Why NO

`/candidates/remote-startup-jobs` and `/startup-job-board` show "Loading
open roles…" and fill the list from a JavaScript widget
(`udjobswidget-1.0.0.js`) that calls Underdog's own API; the HTML has no
roles. Even with roles, company names are hidden, so jobs could not be
matched or applied to without an account.

## References

| Link | What | Checked |
|---|---|---|
| <https://underdog.io/robots.txt> | no rules | 2026-12-10 |
| <https://underdog.io/terms> | clause (e) scraping ban (2020-09-10) | 2026-12-10 |
| <https://underdog.io/startup-job-board> | no roles in HTML | 2026-12-10 |
