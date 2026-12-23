# torchcapital (Torch Capital Talent Connect)

| | |
|---|---|
| Status | researched 2026-12-10 — **NO**: the page is a static shell; jobs load in the browser from an API |
| Method | none |

## What the site is

Torch Capital's (consumer-focused VC) portfolio job table: "Companies Hiring
and Open Roles" with columns Date Added, Company, Sector, Role/Title, City,
Point of Contact, Link. An older Next.js static export, not Getro or
Consider.

## Access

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
