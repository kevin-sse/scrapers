# flexjobs (FlexJobs)

| | |
|---|---|
| Status | researched 2026-12-10 — verdict: **NO** (edge resets our requests; full listings are behind a paid subscription) |
| Method | none |
| Company list needed | — |

## What the site is

A paid remote and flexible job board (same owner group as Remote.co). Job
seekers pay a subscription to see company names and apply links; free
visitors see partial listings.

## Access

- **robots.txt:** `https://www.flexjobs.com/robots.txt` → no response: the
  HTTP/2 stream was reset (`INTERNAL_ERROR`) twice, and an HTTP/1.1 try timed
  out after 30 s. The same pattern appears on remote.co, where the TLS
  handshake succeeds (DigiCert certificate for Bold Limited) and the server
  then drops the request, so this is the server or its edge refusing our
  client. Probing stopped (3 requests).
- **Terms:** not read (host unreachable for us).
- **Login / payment:** company and apply link need a paid membership.

## Risks and solutions

Nothing to build. Even if reachable, the paywall hides the fields we need.

## Plan

None.

## References

| Link | What | Checked |
|---|---|---|
| <https://www.flexjobs.com/robots.txt> | stream reset / timeout, no content | 2026-12-10 |
