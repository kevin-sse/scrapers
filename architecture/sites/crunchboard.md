# crunchboard (CrunchBoard, TechCrunch job board)

| | |
|---|---|
| Status | researched 2026-12-10 — **NO**: host answers 403 |
| Method | none |

## What the site is

CrunchBoard was TechCrunch's job board. The domain no longer serves it.

## Access

- `http://www.crunchboard.com/robots.txt` and `http://www.crunchboard.com/jobs/`
  both returned **HTTP 403** with body `error code: 1014`. That is
  Cloudflare's "CNAME cross-user banned" error: the domain points at a
  Cloudflare-hosted target that refuses it. The board is effectively gone
  (misconfigured or retired), not just blocking bots.
- Per the research limits, no more requests were made. Terms not checked.

## Plan

Drop. Recheck only if a working URL for CrunchBoard turns up.

## References

| Link | What | Checked |
|---|---|---|
| <http://www.crunchboard.com/jobs/> | 403, `error code: 1014` | 2026-12-10 |
| <http://www.crunchboard.com/robots.txt> | 403, `error code: 1014` | 2026-12-10 |
