# zippia (Zippia)

| | |
|---|---|
| Status | researched 2026-12-10 — verdict: **NO** (Cloudflare Turnstile "Verifying you are human" page) |
| Method | none |
| Company list needed | — |

## What the site is

A career-research site with a job board fed by job distribution feeds
(mixed sources, many reposted from other boards). Not in the 2026-12-03
registry. Likely low unique value for remote US SWE jobs.

## Access

- **Bot protection:** `https://www.zippia.com/remote-software-engineer-jobs/`
  → HTTP **200**, but the body is a Cloudflare Turnstile check: "Verifying
  you are human. This may take a few seconds." No jobs in it. Probing
  stopped (D36). The terms page shows the same check to our reader.
- **robots.txt** (200): `*` disallows `/api/`, `/jobClick*`, `/autocomplete/`,
  `/user/` and similar; job list paths are not disallowed.
- **Terms:** `https://www.zippia.com/terms/` → the same human check; not read.

## Risks and solutions

Nothing to build.

## Plan

- Adapter: **none**.

## References

| Link | What | Checked |
|---|---|---|
| <https://www.zippia.com/remote-software-engineer-jobs/> | Turnstile check, no jobs | 2026-12-10 |
| <https://www.zippia.com/robots.txt> | list paths allowed, `/api/` disallowed | 2026-12-10 |
| <https://www.zippia.com/terms/> | blocked by the same check | 2026-12-10 |
