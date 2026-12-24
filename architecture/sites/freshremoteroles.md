# freshremoteroles (Fresh Remote Roles)

| | |
|---|---|
| Status | **live** since 2026-12-24, every 12 h (`sources/freshremoteroles.py`) |
| Method | documented public JSON API, no key: `GET https://freshremoteroles.com/api/v1/jobs?direction=engineering` |
| `job_id` | `frr-` + the API's `id` |
| Company list needed | no |

## What the site is

About 6,800 fully remote jobs copied from company career pages; 830 are in
engineering. New jobs arrive in one batch a day, around 11:00 UTC.

**Unique value:** small. On 2026-12-24, 26 jobs of the last 7 days matched our
criteria and 17 of them were already in the Jobs sheet (same company and title).

## Access

- **Terms** (<https://freshremoteroles.com/terms>, 2026-12-14): "Use the
  documented interfaces for automated collection." and "Do not scrape site pages
  in bulk". Each listing must link to its Fresh Remote Roles page, so `job_url`
  is that page.
- **Limit:** 30 requests a minute. We send about 9 per run.
- **API docs:** <https://freshremoteroles.com/developers/api>

## How it is fetched

One filter is allowed per request, so we ask for `direction=engineering` and
filter countries ourselves. 100 jobs a page; the next page's address is in
`next` and pins the catalog version. We read every page.

A job is open to the US when `worldwide` is true or `countries` has `US`. An
empty `countries` alone does not mean worldwide.

**Options** (`criteria.source`): `direction`, `max_pages` (default 15).

## Limits of the data

- No employer link and no description in the list, so `desc_sig` is blank and
  the clearance flags see only the title. Descriptions need one request per job;
  not done.

## References

| Link | What | Checked |
|---|---|---|
| <https://freshremoteroles.com/developers/api> | API docs | 2026-12-24 |
| <https://freshremoteroles.com/terms> | terms | 2026-12-24 |
