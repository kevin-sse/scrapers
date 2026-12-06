# remotive

| | |
|---|---|
| Status | **live** since 2026-12-04 (roadmap step 1) |
| Code | [`src/scrapers/sources/remotive.py`](../../src/scrapers/sources/remotive.py) |
| Method | public JSON API, no key |
| `job_id` prefix | `rmt-` + Remotive's id |
| Company list needed | no |
| Fits the goal | medium: remote-first, but the free feed is tiny |

## How it's fetched

`GET https://remotive.com/api/remote-jobs?category={category}`, one call per run.

- Answers `{"jobs": [...]}`.
- **The free feed ignores the category**: it returns ~16 jobs from all
  fields (tested 2026-12-04). The title filter does the work.

## Terms

From the response:
- link back to Remotive and name it as the source;
- jobs are **delayed 24 hours**;
- call "a couple of times a day (we advise max. 4 times a day)".

So this site runs weekly: `interval_hours` = **168** (set 2026-12-04).
Never set it below 6. More than 2 requests a minute are blocked.

## What the site gives

| Jobs column | Remotive field | Notes |
|---|---|---|
| `job_id` | `id` | `rmt-{id}` |
| `title` | `title` | |
| `job_url`, `apply_links` | `url` | Remotive page. The company's link isn't given: the page's Apply button is script-only (checked 2026-12-06) |
| `company` | `company_name` | |
| `location` | `candidate_required_location` | free text: `Worldwide`, `USA`, … |
| `work_mode` | none | always `remote` |
| `posted_at` | `publication_date` | no time zone given, treated as UTC; written as the US Central date |
| `salary` | `salary` | free text |
| description | `description` | HTML |

Not used: `job_type` (`full_time`, `contract`, …), `tags`, `category`.

## Options (`criteria.source`)

| Key | Meaning | Default |
|---|---|---|
| `category` | API category (currently ignored by the free feed) | `software-development` |

## Check frequency

The 16 jobs span about a month, so the window is long. The terms cap us at
about 4 calls a day: never set `interval_hours` below 6, whatever
`suggested_interval_h` says.

## Flags

No structured clearance or citizenship field; `salary` is free text.
`job_type` (`full_time`, `contract`, …) is available but not used.

## Not used yet

The docs list `search` (title and description), `company_name` and `limit`
parameters. `search` could take the `title_include` phrases, but each phrase
is one more call against a 4-a-day budget, so only worth it if the plain
feed proves too small.

## When it changes

- If the category starts working, more jobs will come per call. Nothing else
  changes.
- Response shape: fix `parse()`, refresh `tests/fixtures/remotive.json`.

## History

- 2026-12-04: live; found that the free feed ignores the category.

## References

| What | Link | Checked |
|---|---|---|
| API docs | <https://github.com/remotive-io/remote-jobs-api> (remotive.com/api-documentation redirects there) | 2026-12-04 |
| Terms (from the docs) | jobs delayed 24 h; link back and name Remotive; max ~4 calls a day; **don't pass jobs on to other job sites** (Jooble, Google Jobs, LinkedIn named) or use them to collect signups. A paid private API exists | 2026-12-04 |

Our use: jobs go into your own sheet and AiRG, not to another job board.

Live keys seen 2026-12-04: top level `00-warning, 0-legal-notice, job-count,
total-job-count, jobs`.
