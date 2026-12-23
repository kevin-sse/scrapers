# stillhiring (StillHiring.today)

| | |
|---|---|
| Status | researched 2026-12-10 — **NO**: the list lives in an embedded Airtable view that only loads through Airtable's internal API |
| Method | none |

## What the site is

"Who's Still Hiring?": a community-sourced list of tech companies still
hiring, built on **Super** (a Notion-to-website tool; `super.so`) with an
embedded **Airtable** shared view (`airtable.com/embed/shrI8dno1rMGKZM8y`,
table `tblKU0jQiyIX182uU`). The Notion page was last edited 2026-08-20. It
lists companies, not jobs.

## Access

- The company rows are not in the HTML; the Airtable view loads them from
  Airtable's internal endpoints with tokens taken from its page script.  No CSV or RSS export is offered.

## Plan

Drop as an automated source. If wanted, open the Airtable view by hand once
and copy company names into the discovery candidates.

## References

| Link | What | Checked |
|---|---|---|
| <https://stillhiring.today> | Super/Notion page with embedded Airtable view | 2026-12-10 |
