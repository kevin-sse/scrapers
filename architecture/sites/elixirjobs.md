# elixirjobs (Elixir Jobs)

| | |
|---|---|
| Status | researched 2026-12-10 — verdict: **SKIP** (about 3 jobs a month) |
| Method | RSS: `https://elixirjobs.net/rss` |
| Company list needed | no |

## What the site is

A small board for Elixir (programming language) jobs, posted by employers.

**Unique value vs our sources:** real but tiny. Small Elixir shops that may
not be on our boards, but 10 jobs in almost 4 months.

## How it would be fetched

```
GET https://elixirjobs.net/rss      (tested, 10 items, 24 KB)
```

- 10 items, 2026-08-14 to 2026-12-03.
- Fields: `title`, `link`, `pubDate`, `description` (HTML that starts with
  "Job place: Remote/Onsite/Both", "Job type", "Job location", then the
  full text). Company is only in the text.

## Risks and solutions

Not built.

## Plan

None. If wanted later: one RSS request a week, parse "Job place" and "Job
location" from the description. Effort S.

## References

| Link | What | Checked |
|---|---|---|
| <https://elixirjobs.net/rss> | 10 items over 4 months | 2026-12-10 |
