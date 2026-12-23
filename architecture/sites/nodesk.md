# nodesk (NoDesk)

| | |
|---|---|
| Status | researched 2026-12-10 — verdict: **readable, not built** |
| Method | RSS: `https://nodesk.co/remote-jobs/engineering/index.xml` (10 newest engineering jobs); region only on the HTML list |
| `job_id` | `nd-` + the job slug from `guid` (`/remote-jobs/<slug>/`) |
| Company list needed | no |

## What the site is

A curated remote-jobs board (static Hugo site behind Cloudflare). Employers
pay to post; the team also adds jobs. About 13 new jobs a day across all
categories; about 2 in 3 are US-only.

**Unique value vs our sources:** medium. Many smaller companies we don't
list (ECP, ONE, Intermedia, Benzinga, Burq, Solvative) next to some we do
(Zocdoc, ClickHouse, Stripe).

## Access

- **Login:** none.

## How it would be fetched

```
GET https://nodesk.co/remote-jobs/engineering/index.xml    (tested, 10 items, 19 KB)
GET https://nodesk.co/remote-jobs/index.xml                (tested, 10 items, all categories)
```

- Feed fields: `title` ("<role> at <company>"), `link`/`guid`, `pubDate`,
  `description` (first paragraphs only). **No location, region or salary.**
- Region filter: there is no US feed (`/remote-jobs/us/index.xml` → 404).
  The HTML list `https://nodesk.co/remote-jobs/` (172 KB, ~50 cards) shows
  per card: title, company, "Remote: US / Canada / UK / Asia / Europe /
  Worldwide", category, job type, salary, but no date. Options: (a) feed +
  HTML list page and join on slug, 2 requests; (b) feed only and let the
  merger drop non-US jobs from the job page later. (a) is simpler.
- Engineering feed window: 10 items from 2026-12-07 to 2026-12-10, about
  3 days. On the list page 9 of 11 engineering cards said "Remote: US".
- Volume: ~3 engineering jobs a day, ~2 of them US software: **~2 a day**.
- Interval: every 24 h (window ~3 days).

Fixture: `tests/fixtures/nodesk.xml` (first 5 items of the engineering feed,
descriptions cut to 700 characters).

## Risks and solutions

| Risk | Handling |
|---|---|
| Feed has no region | Join with the HTML list page, or filter later |
| Only 10 items in the feed | Poll every 24 h; `window_h` shows misses |
| Cloudflare could add a challenge | Stop and record `blocked` |

## Plan

- Adapter: **RSS** (+ optional HTML cards for region). Effort: **S**.
- Done when: one run reads 10 items; only US jobs pass.

## References

| Link | What | Checked |
|---|---|---|
| <https://nodesk.co/remote-jobs/engineering/index.xml> | 10 items, ~3 days | 2026-12-10 |
| <https://nodesk.co/remote-jobs/> | HTML cards with region | 2026-12-10 |
