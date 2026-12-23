# virtualvocations (Virtual Vocations)

| | |
|---|---|
| Status | researched 2026-12-10 — verdict: **NO** (paywall) |
| Method | none. The RSS feed is public but hides the company, and the job page shows company and apply link only to paying members |
| Company list needed | no |

## What the site is

A paid remote-jobs service ("Full access to 34,831 remote jobs from
human-vetted companies"). Job seekers buy a premium membership to see the
company and apply.

**Unique value vs our sources:** cannot be used: without the company name or
apply link a job can't be matched or applied to.

## Access

- **Login / paid:** job page
  `https://www.virtualvocations.com/job/lead-software-engineer-3380125-i.html`:
  "The complete job description is available to premium members", company
  fields empty, "Join to Apply".

## How it would be fetched (findings)

- `GET https://www.virtualvocations.com/rss` → 50 items: `title`, `link`,
  `description` (summary), `guid`. No date, no company, no location.

## Risks and solutions

Not usable without a paid account.

## Plan

None.

## References

| Link | What | Checked |
|---|---|---|
| <https://www.virtualvocations.com/rss> | 50 items, no company | 2026-12-10 |
| <https://www.virtualvocations.com/job/lead-software-engineer-3380125-i.html> | premium-only details | 2026-12-10 |
