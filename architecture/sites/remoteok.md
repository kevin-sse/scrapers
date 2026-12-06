# remoteok

| | |
|---|---|
| Status | **live** since 2026-12-04 (roadmap step 1) |
| Code | [`src/scrapers/sources/remoteok.py`](../../src/scrapers/sources/remoteok.py) |
| Method | public JSON API, no key |
| `job_id` prefix | `rok-` + Remote OK's id |
| Company list needed | no |
| Fits the goal | high: remote-first, many small companies, but few US software roles |

## How it's fetched

`GET https://remoteok.com/api`, one call per run.

- Returns an array. **Element 0 is a legal notice** (no id), skipped; the
  jobs follow.
- Only the **latest ~100 jobs**, all categories. On 2026-12-02 that covered
  about 5 days.
- No paging and no filters: everything is filtered on our side.

## Terms

The legal notice in the response says: link back to the Remote OK page,
name Remote OK as the source, and don't use their logo. So `job_url` is
always Remote OK's own page and `job_site` is `remoteok`.

## What the site gives

| Jobs column | Remote OK field | Notes |
|---|---|---|
| `job_id` | `id` | `rok-{id}` |
| `title` | `position` | |
| `job_url` | `url` | Remote OK page. The company's own link isn't public: `apply_url` equals `url`, and `/l/{id}` redirects back to it (checked 2026-12-06) |
| `apply_links` | `apply_url` | a Remote OK redirect page, not the company's form |
| `company` | `company` | |
| `location` | `location` | free text: `US Only`, `Worldwide`, … |
| `work_mode` | none | always `remote` |
| `posted_at` | `date` | ISO with time |
| `salary` | `salary_min`, `salary_max` | `0` means none |
| description | `description` | HTML |

Not used: `tags`, `logo`, `company_logo`.

## Options (`criteria.source`)

None. How often: `interval_hours` = **24** (set 2026-12-04).

## Check frequency

The feed reaches back only as far as its newest 100 jobs, so `window_h`
matters here. If `window_h` falls below the time between runs,
`last_counts` shows *"feed window shorter than time since last fetch: jobs
may be missed"*. Measured 2026-12-04: `window_h` 89 (the newest 100 jobs
went back 3.7 days). The 6-hour schedule is far inside that, and the window
caps the suggestion at 24 h even when no matching jobs appear.

## Flags

No structured clearance or citizenship field; flags come from the
description text. `tags` (e.g. `engineer`, `python`) are available but not
used.

## Quirks

- **Double-encoded text:** UTF-8 that was read as Latin-1 (`â\x80\x93`
  instead of `–`). `repair_text` fixes it only when the result decodes
  cleanly, so real accents like `Zürich` stay.
- Few matches: 1 of 100 on the first run.

## When it changes

- Response shape: fix `parse()`, refresh `tests/fixtures/remoteok.json`.
- If the legal notice moves or disappears, nothing breaks: items without an
  id are skipped.

## History

- 2026-12-04: live; text repair added.

## References

| What | Link | Checked |
|---|---|---|
| API docs | none beyond the `legal` item in the response | 2026-12-04 |
| Terms | <https://remoteok.com/legal> (updated 2026-10-26) | 2026-12-04 |
| Attribution | "link back (with follow, and without nofollow!) to the URL on Remote OK and mention Remote OK as a source… If you do not we'll have to suspend API access." No logo without permission | 2026-12-04 |
| robots.txt | 1-second crawl delay; blocks AI-training bots and `?action=get_jobs`; `/api` not blocked | 2026-12-04 |

A field `verified` appeared on 2026-12-04 (caught by the field check).
