# remoteco (Remote.co)

| | |
|---|---|
| Status | researched 2026-12-10 — verdict: **NO** (server drops our requests after TLS) |
| Method | none |
| Company list needed | — |

## What the site is

A remote job board owned by Bold Limited (the TLS certificate is issued to
"Bold Limited, CN=www.bold.com"), the same group as FlexJobs. Many listings
point into FlexJobs' paid membership.

## Access

- `https://remote.co/robots.txt` → HTTP/2 stream reset (`INTERNAL_ERROR`)
  twice; HTTP/1.1 timed out after 30 s. The TLS handshake completes and the
  certificate verifies, then the server closes the request without an
  answer, so the edge is refusing our client. Probing stopped.
- **Terms, login:** not read.

## Plan

None.

## References

| Link | What | Checked |
|---|---|---|
| <https://remote.co/robots.txt> | stream reset / timeout after TLS | 2026-12-10 |
