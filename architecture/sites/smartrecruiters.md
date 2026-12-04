# smartrecruiters

| | |
|---|---|
| Status | **deferred** (after step 2) |
| Code | `src/scrapers/sources/smartrecruiters.py` (not built) |
| Method | public JSON API, no key |
| `job_id` prefix | `sr-{id}` |
| Company list needed | **yes** |

## How it's fetched

`GET https://api.smartrecruiters.com/v1/companies/{company}/postings?limit=100&offset=N`

- Answers `{content, totalFound, offset, limit}`; page until `offset ≥ totalFound`.
- The company id is case-sensitive and must be exact; a wrong one returns an
  empty body (seen with `Visa`): a company error.

## What the site gives

| Jobs column | Field | Notes |
|---|---|---|
| `title` | `name` | |
| `company` | `company.name` | |
| `job_url` | `https://jobs.smartrecruiters.com/{company}/{id}` | **verify** |
| `posted_at` | `releasedDate` | |
| `work_mode` | `location.remote`, `location.hybrid` | |
| country | `location.country` | lowercase ISO, e.g. `pl` |
| description | none in the list | flags and stack from the title only |

## Search instead of a company list

The Posting API takes `q` (title and location), `limit` (max 100),
`offset`, `locationType=REMOTE`, `country`, `releasedAfter` (ISO time) and
more. Per company only, so it still needs a company list.

## Flags

`experienceLevel` is structured. No clearance field.

## References

| What | Link | Checked |
|---|---|---|
| Posting API docs | <https://developers.smartrecruiters.com/reference/v1listpostings> | 2026-12-04 |
| Rate limits | not checked | — |
