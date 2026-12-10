# gunio (Gun.io)

| | |
|---|---|
| Status | researched 2026-12-10 — verdict: **SKIP** (talent marketplace: 4 anonymous role briefs, apply to Gun.io; terms forbid scraping) |
| Method | none |
| Company list needed | — |

## What the site is

A freelance/contract talent marketplace. You apply to Gun.io ("Complete a
quick screening, a basic profile, and an intro call with our team. Then
we'll introduce you to clients"), not to a company. `https://gun.io/jobs/`
shows **4 role briefs** with no company name, date, location or apply link
(e.g. "AI/ML backend engineer — A Series B SaaS company…"); "See All Jobs"
goes to `https://app.gun.io/sign-up/`.

**Are they real company job postings?** No. They are anonymised briefs for
engagements Gun.io staffs; there is nothing to match against a company
posting and no way to apply directly.

## Access

- **robots.txt:** `*` allowed (Yoast block `Disallow:` empty); blocks
  `/feed/`, tracking parameters and some WordPress paths.
- **Terms** (<https://gun.io/terms-of-use/>, last updated 2020-03-26): "you
  will not access (or attempt to access) the Site through any robot, spider,
  or other automated means (including use of scripts or web crawlers); that
  you will not "screen scrape", "monitor", "mine", "copy", or "mirror" the
  Site; that you will not conduct any systematic or automated data
  collection activities (including without limitation scraping, data
  mining, data extraction and data harvesting) … without our express
  written consent".
- **Bot protection seen:** none (4 requests, all 200).
- **Login:** the full list needs a Gun.io account.

## References

| Link | What | Checked |
|---|---|---|
| <https://gun.io/robots.txt> | all allowed except feeds/tracking | 2026-12-10 |
| <https://gun.io/terms-of-use/> | automated access forbidden | 2026-12-10 |
| <https://gun.io/jobs/> | 4 anonymous briefs | 2026-12-10 |
