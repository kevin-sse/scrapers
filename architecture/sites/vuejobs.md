# vuejobs (VueJobs)

| | |
|---|---|
| Status | researched 2026-12-10 — verdict: **SKIP** (reachable, but Vue-only and mostly non-US: under 1 US-remote job a day) |
| Method | page data (`__NUXT_DATA__`) on `https://vuejobs.com/jobs/place/remote`, 25 jobs |
| Company list needed | no |

## What the site is

A Vue.js job board ("1,099 jobs available, 126 added this week") that says
its listings "come straight from companies' ATS and career pages". Jobs are
worldwide; the remote list's 25 jobs included one US-only role (Toolkit LLC,
"Must reside in the United States"), the rest Europe, LATAM, Asia or
unstated.

**Unique value vs our sources:** low. A Vue-only slice of ATS postings we
mostly read already, with few US-remote jobs.

## Access

- **Login:** not needed.

## How it would be fetched (findings)

- `GET https://vuejobs.com/jobs/place/remote` → 200, Nuxt page; the
  `__NUXT_DATA__` payload holds 25 jobs, sorted "Recommended" (not newest).
- Fields: `id, slug, title, description (HTML), locations,
  remote_countries, work_type, work_place, seniority, visa_sponsorship,
  work_authorization, security_clearance, salary, apply_url, organization,
  published_at`.
- Remote/US: `work_place` = remote and `remote_countries` / `locations`
  containing the US.

## Plan

None. Revisit only if US-remote volume grows.

## References

| Link | What | Checked |
|---|---|---|
| <https://vuejobs.com/jobs/place/remote> | 25 remote jobs in `__NUXT_DATA__` | 2026-12-10 |
| <https://vuejobs.com/llms.txt> | LLM index | 2026-12-10 |
