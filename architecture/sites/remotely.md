# remotely (Remotely, tryremotely.com)

| | |
|---|---|
| Status | **live** since 2026-12-24, every 6 h (`sources/remotely.py`) |
| Method | documented public JSON API, no key: `GET https://tryremotely.com/api/v1/job-listings?offset=0&limit=100` |
| `job_id` | `rly-` + the job's `slug` |
| Company list needed | no |

## What the site is

82,796 remote, hybrid and on-site jobs of every kind, copied from company
career pages and from Jobgether. We found it through anywhereroles.com, where
it was the one source we did not read yet.

**Unique value:** small. On 2026-12-24, 5 of the newest 939 jobs (about 17
hours) matched our criteria and 4 were already in the Jobs sheet.

## Access

- **API conditions** (<https://tryremotely.com/api>): link to the job's page on
  Remotely, name it as the source, and "do not submit Remotely jobs to
  third-party websites". We keep the jobs in a private sheet.
- **Limit:** 100 requests a minute. We send 10 per run.

## How it is fetched

Newest first, 100 a page, no filter by field or country, so we read 10 pages
and filter here. `pubDate` is Unix seconds.

**Options** (`criteria.source`): `max_pages` (default 10).

## Limits of the data

- `locations` mixes countries, regions and cities. The row sets
  `accept_unknown_country: false`, so a bare city such as "Strasbourg" doesn't
  pass as a US job. A US city alone is lost too.
- "Worldwide" also appears on jobs that clearly aren't (an on-site shop job),
  so check the country on the job page.
- `applicationLink` is the site's own page, not the employer's form.

## References

| Link | What | Checked |
|---|---|---|
| <https://tryremotely.com/openapi.json> | API contract | 2026-12-24 |
| <https://tryremotely.com/api> | API docs and conditions | 2026-12-24 |
| <https://tryremotely.com/legal/terms-and-conditions> | terms; nothing on automated reading | 2026-12-24 |
