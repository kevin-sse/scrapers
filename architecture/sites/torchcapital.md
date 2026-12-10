# torchcapital (Torch Capital Talent Connect)

| | |
|---|---|
| Status | researched 2026-12-10 — **NO**: the page is a static shell; jobs load in the browser from an API that is out of bounds |
| Method | none available within the rules |

## What the site is

Torch Capital's (consumer-focused VC) portfolio job table: "Companies Hiring
and Open Roles" with columns Date Added, Company, Sector, Role/Title, City,
Point of Contact, Link. An older Next.js static export, not Getro or
Consider.

## Access

- **robots.txt:** none (`/robots.txt` returns the app's HTML with status 404).
- **Terms:** none linked on the page.
- **Bot protection seen:** none; 2 requests → 200/404.
- **Data in HTML:** `__NEXT_DATA__` has empty `pageProps`; the table renders
  "0-0 of 0". Rows come from a client-side call.

## How it would be fetched

Not possible with page HTML only.

## Plan

- No adapter. Small portfolio, few US remote SWE roles expected.

## References

| Link | What | Checked |
|---|---|---|
| <https://talentconnect.torchcapital.vc/browse/jobs> | empty static shell | 2026-12-10 |
| <https://talentconnect.torchcapital.vc/robots.txt> | 404 | 2026-12-10 |
