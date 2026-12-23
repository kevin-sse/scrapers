# underdog (Underdog.io)

| | |
|---|---|
| Status | researched 2026-12-10 — verdict: **NO** (no job data in the pages; roles load from a widget API; company names hidden until you apply through an account) |
| Method | none usable |
| Company list needed | — |

## What the site is

A curated hiring marketplace for startups (NYC, SF, remote). Candidates
apply once, get vetted, and companies request intros. Its public pages
say "Company names on Underdog roles stay confidential until you apply."

## Access

- **Login:** an approved candidate account is needed to see companies and
  apply.

## Why NO

`/candidates/remote-startup-jobs` and `/startup-job-board` show "Loading
open roles…" and fill the list from a JavaScript widget
(`udjobswidget-1.0.0.js`) that calls Underdog's own API; the HTML has no
roles. Even with roles, company names are hidden, so jobs could not be
matched or applied to without an account.

## References

| Link | What | Checked |
|---|---|---|
| <https://underdog.io/startup-job-board> | no roles in HTML | 2026-12-10 |
