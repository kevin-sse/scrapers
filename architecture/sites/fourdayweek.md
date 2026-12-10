# fourdayweek (4 Day Week)

| | |
|---|---|
| Status | **live** since 2026-12-10, every 24 h (`sources/fourdayweek.py`) |
| Method | documented public JSON API, no key: `GET https://4dayweek.io/api/v2/jobs` |
| `job_id` | `4dw-` + the API's `id` (UUID) |
| Company list needed | no |

## What the site is

A job board for jobs with better work-life balance: 4-day weeks, 9-day
fortnights, flexible hours, generous PTO. It says it has "37,000+ live jobs
across 2,400+ companies" (`llms.txt`). Despite the name, most engineering
listings are ordinary full-time jobs tagged with a perk: in our sample the
`schedule_type` values were `unlimited_pto` 29, `best_place_to_work` 22,
`part_time` 11, `flexible_hours` 10, `9_day_fortnight` 7, others small.

**Unique value vs our sources:** medium. Many jobs are from companies we read
on Greenhouse / Ashby (Anthropic, Airbnb, Twilio, Grafana Labs), but it also
carries Workday and other ATS companies we don't read (Capital One, Parsons,
Nutanix, Ohio State University, BHG Financial), with salary on most rows.

## Access

- **robots.txt** (`User-Agent: *`): `Allow: /api/v1`, `Allow: /api/v2`,
  `Allow: /api/mcp`, then `Disallow: /api/`; also disallows `/job-search`,
  `/company-search`, account pages. The v2 jobs API is allowed.
- **Developer docs** (<https://4dayweek.io/developers>): "A free, public,
  no-auth JSON API for the live jobs on 4dayweek.io. … designed for scripts,
  dashboards, and aggregators. If you build something cool with it, a link
  back to 4dayweek.io is all we ask." Rate limit "60 requests per minute per
  IP"; "Jobs are refreshed a few times per day … a few polls per hour is
  plenty." "A new listing can take up to 48 hours to appear here."
- **Terms** (<https://4dayweek.io/terms>, "Last updated: November 2026"), §10
  Prohibited Uses: "Scraping, crawling, harvesting, or using any automated
  means to access, collect, or extract data from the Service without our
  prior written permission. … This restriction does not apply to our
  documented public API and MCP endpoint". So the API is allowed; HTML pages
  are not.
- **Bot protection seen:** none. 5 requests, all 200.
- **Login:** none for the API.

## How it would be fetched

Tested 2026-12-10 (one call):

```
GET https://4dayweek.io/api/v2/jobs?category=engineering&work_arrangement=remote&country=United%20States&limit=100
```

- Response `{data, page, limit, total, has_more}`; this query: `total: 1363`,
  100 items, newest first (`sort=date` is the default).
- Other parameters: `page`, `level`, `schedule`, `skills`, `salary_min/max`,
  `posted_after` (days ago), `q` (full text). `limit` max 100.
- Fields per job: `id, slug, title, description` (plain text), `url`
  (4dayweek page), `category, role, level, schedule_type,
  hours_per_week_min/max, work_arrangement, locations[]` (`country,
  continent, work_arrangement, is_primary`), `salary_min, salary_max`
  (**in cents**), `salary_currency, salary_period, skills, stack, tools,
  posted_at` (ISO), `company{name, slug, website, …}`.
- Apply link: none in the API; `job_url` = `url` (the 4dayweek page). The
  merger can match the company's own posting from other sources.
- Remote/US: the `country` + `work_arrangement` filters do it server side;
  check `locations[].country == "United States"` and
  `work_arrangement == "remote"` again in the adapter.
- Software only: `category=engineering` still includes "GTM Engineer",
  "Solutions Architect", "Sr Clinical Apps Analyst", engineering managers;
  the usual `title_include` filter handles that.
- Volume: the 100 items span 2026-12-01 to 2026-12-08 (about 13 a day;
  listings appear up to 48 h late), so one request reaches back ~7 days.
- Interval: every 24 h, one request (two if `has_more` and the oldest item
  is newer than the last run).

Fixture: `tests/fixtures/fourdayweek.json` (first 5 items of the call above,
descriptions cut to 600 characters).

## Risks and solutions

| Risk | Handling |
|---|---|
| Listings up to 48 h late | `window_h` covers it; dedupe by `id` |
| Salary in cents | Divide by 100 in the adapter; test it |
| Engineering category is broad | Title filter in the run loop |
| Heavy overlap with ATS boards | Merger dedupes |
| API change | `used_fields` check; the OpenAPI spec is at `/openapi.yaml` |

## Plan

- Adapter: **JSON API**. Effort: **S**.
- Done when: one run reads 100 items; only US remote jobs pass; salary is in
  dollars; `job_id` `4dw-{id}` stable.

## References

| Link | What | Checked |
|---|---|---|
| <https://4dayweek.io/robots.txt> | allows `/api/v1`, `/api/v2`, `/api/mcp` | 2026-12-10 |
| <https://4dayweek.io/llms.txt> | API overview, rate limit | 2026-12-10 |
| <https://4dayweek.io/developers> | API docs, fair use | 2026-12-10 |
| <https://4dayweek.io/terms> | §10, API exception (updated November 2026) | 2026-12-10 |
| <https://4dayweek.io/api/v2/jobs?category=engineering&work_arrangement=remote&country=United%20States&limit=100> | 100 items, total 1363 | 2026-12-10 |
