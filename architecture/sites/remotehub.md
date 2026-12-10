# remotehub (Remote Hub)

| | |
|---|---|
| Status | researched 2026-12-10 — verdict: **NO** (unreachable from this machine: TLS connection dropped before the handshake) |
| Method | none |
| Company list needed | — |

## What the site is

A remote job board with email alerts for remote candidates. Little public information about its current listings.

**Unique value vs our sources:** unknown; likely low (small general remote
board).

## Access

- `https://www.remotehub.com/` and `https://www.remotehub.com/robots.txt` → **no connection**: `SSL_connect:
  SSL_ERROR_SYSCALL` on 3 tries over two minutes. The same error appeared
  for `www.usajobs.gov` and `www.opm.gov`, while other hosts worked, so
  the fault may be in this machine's network path rather than the site.
  Not a confirmed block.
- **robots.txt, terms, bot protection, login:** not read.

## Plan

Recheck once from a GitHub Actions runner (where the scraper runs) before
deciding. If it answers there, do the full check (robots, terms, feed).

## References

| Link | What | Checked |
|---|---|---|
| <https://www.remotehub.com/robots.txt> | TLS error, no response | 2026-12-10 |
