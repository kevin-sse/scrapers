# greenhouse

| | |
|---|---|
| Status | **live** 2026-12-07; how often = `interval_hours` of its `Scrapers` row (12). Design: [step2-sites.md](../step2-sites.md) |
| Code | [`src/scrapers/sources/greenhouse.py`](../../src/scrapers/sources/greenhouse.py) |
| Method | public JSON API, no key |
| `job_id` prefix | `gh-{board}-{id}`, board lowercased |
| Company list needed | **yes**: one call per company board ([company-discovery.md](../company-discovery.md)) |

## How it's fetched

`GET https://boards-api.greenhouse.io/v1/boards/{board}/jobs?content=true`

- The whole board in one response (Stripe: 762 jobs, ~6 MB).
- Greenhouse ignores the board name's case, so `Stripe` and `stripe` are one board.
- Calls per run = number of boards polled, shared with lever and ashby
  through `poll_budget_per_run`.

## What the site gives

| Jobs column | Field | Notes |
|---|---|---|
| `title` | `title` | |
| `company` | `company_name` | |
| `job_url` | `absolute_url` | can be the company's own careers page with `?gh_jid=` |
| `company_url` | host of `absolute_url` when it starts with `www.` | the API has no website; blank for boards on greenhouse.io |
| `apply_links` | `absolute_url`, then `https://job-boards.greenhouse.io/{board}/jobs/{id}` | **verify** the second form works for boards with a custom careers page |
| `posted_at` | `first_published` | `updated_at` changes on every edit |
| `location`, country, `work_mode` | `location.name`, `offices[].name` | free text only; no remote field |
| description | `content` | HTML escaped twice: unescape, then strip tags |
| `salary` | none | blank |

## Check frequency

A full board is read every time, so there's no window (`complete`). The
rate is per board, and boards change slowly. Discovery decides which boards
are polled how often ([company-discovery.md](../company-discovery.md) §4.2).

## Flags

No clearance field. `metadata` holds each company's own custom fields
(e.g. "Workplace Type"); some companies may put clearance there
(unverified). Pay ranges exist only on the single-job endpoint.

## References

| What | Link | Checked |
|---|---|---|
| Job Board API docs | <https://docs.greenhouse.io/job-board.html> (developers.greenhouse.io redirects there) | 2026-12-04 |
| Limits | "Requests may be rate limited for security and traffic reasons"; no number given. Only `content=true`; no paging or filters (`meta.total` gives the count) | 2026-12-04 |
