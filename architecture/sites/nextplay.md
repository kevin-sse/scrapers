# nextplay (Next Play startup jobs)

| | |
|---|---|
| Status | researched 2026-12-10 — verdict: **SKIP**: no ATS links or US-remote filter in the list |
| Method | plain HTTP; Next.js page data (`self.__next_f` flight data) on `/jobs` |
| Company list needed | no |

## What the site is

Next Play is a tech community with a startup job board ("Find jobs at top
startups"). Jobs are pulled from companies' public ATS boards (a job page's
data shows `"source": "ashby-public-board"`). The site also offers
"Explore Next Play with your agent" and jobs carry `includeInMcp: true`, so
an agent (MCP) interface exists; it was not explored.

## How it would be fetched

```
GET https://nextplay.so/jobs
```

- The page embeds the **50 newest jobs** (also listed in an `ItemList`
  JSON-LD). Fields: `id, roleTitle, companyName, companyLogoUrl` (logo.dev
  URL containing the company's domain, e.g. `proximafusion.com`),
  `funding {amount, stage}`, `locations` (free text), `remote` (bool),
  `postedAt` (ISO).
- `?search=software%20engineer` is ignored server-side (same 50 jobs).
  `/jobs/collections/remote-first` renders no jobs in the HTML.
- Job page `/jobs/{id}` adds `type, publishedDate, roleType, skills,
  minComp/maxComp, modelOutput.source` but the apply link is
  `https://nextplay.so/jobs/{id}/apply`, so no
  ATS URL.
- Window: 50 jobs spanned 03:58 → 13:57 UTC on 2026-12-10, **~10 h**
  (~120 jobs a day, all roles, worldwide). 13 of 50 had `remote: true`;
  none was a US-remote software role. Estimate **~2–3 matching a day**.

## Risks and solutions

| Risk | Handling |
|---|---|
| No ATS link, no filter, global mix | Not a job source. Use company names + logo domains to find their Ashby/Greenhouse boards |
| 10 h window | For discovery, a daily read is enough (companies repeat) |
| MCP interface may be a usable feed | Check what it offers before building anything |

## Plan

- No job scraper. Discovery: read `/jobs` once a day, map `companyLogoUrl`
  domain → ATS board via the existing website check. Effort: **S**.

Fixture: `tests/fixtures/nextplay.html` — the flight-data line with 5 of the
50 jobs from `https://nextplay.so/jobs` (logo token redacted).

## References

| Link | What | Checked |
|---|---|---|
| <https://nextplay.so/jobs> | 50 newest jobs in page data | 2026-12-10 |
| <https://nextplay.so/jobs/73cab0ae-98bc-4fcf-939b-aee9b93418de> | job page fields; source `ashby-public-board` | 2026-12-10 |
