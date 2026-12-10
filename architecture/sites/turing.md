# turing (Turing)

| | |
|---|---|
| Status | researched 2026-12-10 — verdict: **NO** (Imperva/Incapsula challenge on `/jobs`; also a talent marketplace) |
| Method | none |
| Company list needed | — |

## What the site is

A talent marketplace: developers apply to Turing, take its vetting tests,
and are matched to client companies. Its "remote developer jobs" pages
(`/remote-developer-jobs/j/…`) describe roles at unnamed US companies that
are filled through Turing.

**Are they real company job postings?** Not directly: the employer is
hidden and you apply to Turing, so they cannot be matched to a company
posting.

## Access

- **robots.txt** (200): `*` disallows `/api/*`, `/lp/*`, `/linkedinjobs.xml`,
  promoted job paths; sitemap `/sitemap.xml`.
- `GET https://www.turing.com/jobs` → 200 but the body is an Incapsula
  challenge ("Request unsuccessful. Incapsula incident ID …"), no jobs.
  Probing stopped.
- **Terms:** not read (blocked).

## References

| Link | What | Checked |
|---|---|---|
| <https://www.turing.com/robots.txt> | `/api/*`, `/linkedinjobs.xml` disallowed | 2026-12-10 |
| <https://www.turing.com/jobs> | Incapsula challenge | 2026-12-10 |
