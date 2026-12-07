# adzuna

| | |
|---|---|
| Status | **off** (merger repo, D40): adzuna.com blocks automated requests, so only the API is possible. Built 2026-12-07, waiting for a key. Its `Scrapers` row is disabled until `ADZUNA_APP_ID` and `ADZUNA_APP_KEY` are set as GitHub secrets. Then: every 12 h. |
| Code | [`src/scrapers/sources/adzuna.py`](../../src/scrapers/sources/adzuna.py) |
| Method | public JSON API with a free key (the step 2 "API key" case) |
| Company list needed | no |

## How it's fetched

`GET https://api.adzuna.com/v1/api/jobs/us/search/{page}`, one search per
title phrase (`queries`, default = `title_include`):

- `title_only={phrase}`, `what_and=remote`, `max_days_old=7`,
  `sort_by=date`, `results_per_page=50`; up to `max_pages` (2) pages,
  stopping at a short page.
- Keys: `app_id` + `app_key` from the environment, never the sheet. The
  scraper turns off `httpx`'s request logging, which would print the key in
  the Actions log.
- Id: `id` → `job_id` `adz-{id}`.
- Work mode: Adzuna has no remote field. "hybrid" in the title or snippet →
  hybrid, else "remote" → remote, else left blank. Every job counts as US
  (the `/us/` search).
- Salary: `salary_min`/`salary_max` only when `salary_is_predicted` is not
  `1` (Adzuna's own estimate is left out).
- `redirect_url` is Adzuna's page for the ad; it goes in `job_url` and
  `apply_links`. The merger's same-role matching links it to the company's
  own posting when another site has it.

## What the API gives

Per job: `id, adref, title, company.display_name, location.display_name,
location.area, description` (a snippet, not the full text), `redirect_url,
created, salary_min, salary_max, salary_is_predicted, contract_type,
contract_time, category, latitude, longitude`.

The saved test response (`tests/fixtures/adzuna.json`) follows the documented
shape; replace it with a real response after the first live run.

## Turning it on

1. Register at <https://developer.adzuna.com/signup> (free, no payment).
2. Put the two values in GitHub secrets `ADZUNA_APP_ID` and
   `ADZUNA_APP_KEY` of the `scrapers` repo.
3. Set the `adzuna` row's `enabled` to TRUE.

## References

| What | Link | Checked |
|---|---|---|
| Search docs | <https://developer.adzuna.com/docs/search> and the parameter spec behind <https://developer.adzuna.com/activedocs> | 2026-12-07 |
| Terms | <https://developer.adzuna.com/docs/terms_of_service>: free key for registered users; "Personal job search" is a listed use; each listing must be credited to Adzuna; limits are shown in your account | 2026-12-07 |
