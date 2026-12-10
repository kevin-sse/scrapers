# virtualvocations (Virtual Vocations)

| | |
|---|---|
| Status | researched 2026-12-10 — verdict: **NO** (paywall; terms forbid scraping) |
| Method | none. The RSS feed is public but hides the company, and the job page shows company and apply link only to paying members |
| Company list needed | no |

## What the site is

A paid remote-jobs service ("Full access to 34,831 remote jobs from
human-vetted companies"). Job seekers buy a premium membership to see the
company and apply.

**Unique value vs our sources:** cannot be used: without the company name or
apply link a job can't be matched or applied to.

## Access

- **robots.txt:** `User-agent: *` `Allow: /`; disallows deep `c-*` search
  paths and `/advanced_search/index/`.
- **Terms of Use** (<https://www.virtualvocations.com/disclaimer>): "you are
  prohibited from framing, scraping, aggregating, hacking, reverse
  engineering, crawling, reproducing … the Website, whether in whole or in
  part, without the prior written consent of Virtual Vocations"; prohibited
  conduct includes "Using a robot, spider, scraper, or other automated
  technology to access the Website".
- **Bot protection seen:** none (4 requests, all 200).
- **Login / paid:** job page
  `https://www.virtualvocations.com/job/lead-software-engineer-3380125-i.html`:
  "The complete job description is available to premium members", company
  fields empty, "Join to Apply".

## How it would be fetched (findings)

- `GET https://www.virtualvocations.com/rss` → 50 items: `title`, `link`,
  `description` (summary), `guid`. No date, no company, no location.

## Risks and solutions

Not usable without a paid account, and the terms forbid automated access.

## Plan

None.

## References

| Link | What | Checked |
|---|---|---|
| <https://www.virtualvocations.com/robots.txt> | allows most | 2026-12-10 |
| <https://www.virtualvocations.com/disclaimer> | Terms of Use: no scraping, no robots | 2026-12-10 |
| <https://www.virtualvocations.com/rss> | 50 items, no company | 2026-12-10 |
| <https://www.virtualvocations.com/job/lead-software-engineer-3380125-i.html> | premium-only details | 2026-12-10 |
