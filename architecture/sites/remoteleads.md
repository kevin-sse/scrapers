# remoteleads (RemoteLeads)

| | |
|---|---|
| Status | researched 2026-12-10 — verdict: **SKIP** (26 software jobs open, ~2 a day, mostly contract gigs) |
| Method | HTML cards on `https://remoteleads.io/jobs/software-engineer/` |
| Company list needed | no |

## What the site is

"Hand-picked freelance leads for freelancers, contractors & agencies", with
paid plans ("Sign up now to keep applying"). Logos come from
`cdn.remoteleaf.com`. Many listings link straight to Greenhouse postings.

**Unique value vs our sources:** very low. `/jobs/software-engineer/`
showed "26 jobs"; the 15 cards on the page were mostly AI-training contract
gigs (micro1 via "Pro Integrate" / "Weekday"), ages 1 hour to 1 month.

## Access

- **Login:** needed to keep applying (paid); browsing is open.

## How it would be fetched (findings)

Server HTML cards: title, company, company size and industry, summary,
relative age ("13 hours ago"), job page `/company/<co>/<slug>-<country>/`.
Only a BreadcrumbList JSON-LD. Matching jobs/day: ~1–2.

## Plan

None.

## References

| Link | What | Checked |
|---|---|---|
| <https://remoteleads.io/jobs/software-engineer/> | 26 jobs | 2026-12-10 |
