# ventureloop (VentureLoop)

| | |
|---|---|
| Status | researched 2026-12-10 — verdict: **NO** (jobs need an account; Hot Jobs need a paid plan; terms forbid scraping) |
| Method | none |
| Company list needed | — |

## What the site is

A board of jobs at venture-backed companies, since 2000. It has been rebuilt
(Next.js) since the 2026-12-03 registry note ("dated site"). The jobs page
says **52,718 roles**, with filters for remote, level, function, company
stage and date posted.

Without an account a visitor sees five preview cards, with the company name
hidden ("VL") and every link going to `/register?next=/jobs/...`. The page
says: "52713 roles available after registration or upgrade" and "Create a
free account to open standard jobs. Free members see eligible jobs outside
VentureLoop Hot Companies."

Unique value: unknown; nothing is readable without logging in.

## Access

- `robots.txt`: Cloudflare-managed. `User-agent: *` → `Allow: /`,
  `Content-Signal: search=yes,ai-train=no,use=reference`; a later group
  disallows `/api/` and `/auth/`. Many AI crawlers are disallowed by name.
- Terms (<https://ventureloop.com/terms>, Acceptable Use): "Do not scrape,
  resell, bulk export, harvest, republish, reverse engineer, overload ... or
  bypass membership access controls, source protections, or security
  controls." Intellectual Property: "may not copy, resell, bulk export, or
  republish the service without permission." Also: "Jobs at VentureLoop Hot
  Companies require paid access."
- Bot protection: none seen (Cloudflare in front, plain requests got 200).
- Login: **required** to see any job detail or company name.

## Why no fetch plan

Reading jobs needs an account (our rules: no logins), its `/api/` is
disallowed, and the terms forbid scraping and bypassing membership controls.

## Plan

- Adapter type: **none**. Effort: —.
- Revisit only if VentureLoop publishes a feed or API.

## References

| Link | What | Checked |
|---|---|---|
| <https://www.ventureloop.com/robots.txt> | allow `/`, disallow `/api/`, `/auth/` | 2026-12-10 |
| <https://ventureloop.com/jobs> | preview only, register to view | 2026-12-10 |
| <https://ventureloop.com/terms> | no scraping, no bypassing membership | 2026-12-10 |
| <https://ventureloop.com/sitemap.xml> | 10 static pages, no jobs | 2026-12-10 |
