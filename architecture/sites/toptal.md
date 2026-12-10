# toptal (Toptal)

| | |
|---|---|
| Status | researched 2026-12-10 — verdict: **NO** (Cloudflare "Sorry, you have been blocked" on the home page; also a talent marketplace) |
| Method | none |
| Company list needed | — |

## What the site is

A freelance talent network: developers apply to Toptal, pass its screening
and are placed on client engagements. Its job pages describe Toptal's own
openings for freelancers, not company postings you apply to.

**Are they real company job postings?** No. Even if reachable, there is no
employer posting to collect.

## Access

- **robots.txt** (200): `*` disallows `/api/`, `/signed_in`, `/track/` and
  similar; content pages allowed.
- `GET https://www.toptal.com/` → **403** Cloudflare "Attention Required!
  … Sorry, you have been blocked. You are unable to access toptal.com".
  Probing stopped.
- **Terms:** not read (blocked).

## References

| Link | What | Checked |
|---|---|---|
| <https://www.toptal.com/robots.txt> | `/api/` disallowed | 2026-12-10 |
| <https://www.toptal.com/> | 403 Cloudflare block | 2026-12-10 |
