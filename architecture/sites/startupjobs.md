# startupjobs (startup.jobs)

| | |
|---|---|
| Status | **built, not switched on** (2026-12-24): see "Seven-day rule" |
| Method | public MCP server, no key: `POST https://api.startup.jobs/mcp`, tool `search_jobs` |
| `job_id` | `suj-` + the job's `id` |
| Company list needed | no |

## What the site is

Jobs at startups, many of them copied from company career pages. The website
shows a bot check to programs; the MCP server is the way in it offers them.

**Unique value:** on 2026-12-24 one search per wanted title found 70 US remote
jobs from the last 7 days. 55 had a title we want (50 distinct by company and
title), and 39 of the 50 were already in the Jobs sheet.

## Seven-day rule

The [API terms](https://startup.jobs/terms/api) (effective 2026-12-14) allow
"personal automations" and "job-search tools that link back". They also say:

- Content fetched through the API "will be refreshed or deleted within seven
  days". Our sheets keep rows and the merger never deletes one (D22), so the
  site stays off until the owner decides how to follow this.
- The title links to the job's page on startup.jobs, never to the employer's form.
- Name startup.jobs as the source; keep others from copying the data in bulk.

## How it is fetched

The search takes one phrase at a time, matched against job titles and company
names. So we send one search per `title_include` phrase and drop repeats by id.
Filters sent: `country=US`, `workplace_type=remote`, `posted_after` 7 days ago.

**Options** (`criteria.source`): `queries` (default: `title_include`),
`country`, `workplace_type`, `days` (7), `max_pages` per search (4, of 50 jobs).

**Limit:** 20 requests a minute, so requests are 3.1 s apart.

## Limits of the data

- Free access seems to run a day or more late: the newest of the 70 jobs was
  38 hours old.
- Search results hold no description, so text flags such as `clearance` stay
  empty. `get_job` has it, at one request a job.

## References

| Link | What | Checked |
|---|---|---|
| <https://startup.jobs/mcp/tools> | tools and parameters | 2026-12-24 |
| <https://startup.jobs/terms/api> | API terms | 2026-12-24 |
