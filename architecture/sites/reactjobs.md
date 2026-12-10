# reactjobs (React Jobs)

| | |
|---|---|
| Status | researched 2026-12-10 — verdict: **SKIP** (10 remote jobs, 1–7 months old) |
| Method | HTML list on `https://reactjobs.io/jobs/reactjs/remote` |
| Company list needed | no |

## What the site is

A React / JavaScript job board (N² LABS, Inc.) that "gather[s] all
opportunities … from the internet": links point to Greenhouse, Workable,
SmartRecruiters, Apple, Naukri and Djinni postings with `?ref=reactjobs.io`.

**Unique value vs our sources:** very low. The remote React page lists 10
jobs, newest "1mo", oldest "7mos"; the home page's newer jobs are mostly
on-site or outside the US and link to ATS boards we already read.

## Access

- **robots.txt**: `User-agent: *` / `Disallow:` (everything allowed).
- **Terms**: `/terms` → 404; only a privacy policy is linked. No terms found.
- **Bot protection seen:** none (nginx). 4 requests: 3 × 200, 1 × 404.
- **Login:** none.

## How it would be fetched (findings)

Server HTML cards: company, location ("Remote / United States"), title,
employment type, relative age ("Posted 1mo"), apply link to the ATS. No
feed, no JobPosting JSON-LD. Matching jobs/day: near 0.

## Plan

None.

## References

| Link | What | Checked |
|---|---|---|
| <https://reactjobs.io/robots.txt> | all allowed | 2026-12-10 |
| <https://reactjobs.io/jobs/reactjs/remote> | 10 jobs, 1–7 months old | 2026-12-10 |
