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

So this site has `min_interval_hours: 5` in its `criteria` cell. 6 would
skip every run GitHub starts a little late.

## What the site gives

| Jobs column | Remotive field | Notes |
|---|---|---|
| `job_id` | `id` | `rmt-{id}` |
| `title` | `title` | |
| `job_url`, `apply_links` | `url` | Remotive page |
| `company` | `company_name` | |
| `location` | `candidate_required_location` | free text: `Worldwide`, `USA`, … |
| `work_mode` | none | always `remote` |
| `posted_at` | `publication_date` | no time zone given, treated as UTC |
| `salary` | `salary` | free text |
| description | `description` | HTML |

Not used: `job_type` (`full_time`, `contract`, …), `tags`, `category`.

## Options (`criteria.source`)

| Key | Meaning | Default |
|---|---|---|
| `category` | API category (currently ignored by the free feed) | `software-development` |
| `min_interval_hours` | Skip runs until this long after the last fetch | `0`; set to `5` in the sheet |

## Check frequency

The 16 jobs span about a month, so the window is long. The terms cap us at
about 4 calls a day: never set `min_interval_hours` below 5, whatever
`suggested_interval_h` says.

## When it changes

- If the category starts working, more jobs will come per call. Nothing else
  changes.
- Response shape: fix `parse()`, refresh `tests/fixtures/remotive.json`.

## History

- 2026-12-04: live; found that the free feed ignores the category.
