# jobspresso (Jobspresso)

| | |
|---|---|
| Status | researched 2026-12-10 — verdict: **SKIP** (duplicates our ATS boards; tiny feed) |
| Method | RSS `https://jobspresso.co/feed/job_feed/` (10 newest, all categories) or HTML block on `https://jobspresso.co/remote-software-jobs/` (20 newest software jobs) |
| Company list needed | no |

## What the site is

A curated remote-jobs board on WordPress (WP Job Manager). Today it mostly
re-lists jobs from well-known tech companies' ATS boards.

**Unique value vs our sources:** low. The 20 newest software jobs were from
Plaid, GoDaddy, MailerLite, Pleo, Thumbtack, Bitwarden, Sysdig, Instacart,
Mozilla, Clear Street, Coalition, Affirm, Ashby, Matillion, Attio — companies
on Greenhouse / Lever / Ashby that we read directly or could add there.

## Access

- **Login:** none.

## How it would be fetched (findings)

- `GET https://jobspresso.co/feed/job_feed/` → 10 items, all posted within
  one minute (batch import), all categories. Fields: `title, link, pubDate,
  description, content:encoded`, and `job:location` (region such as "United
  States", "Europe"), `job:job_type`, `job:company`, `job:salary`,
  `job:job_category`. 10 items is far too short a window.
- `GET https://jobspresso.co/job-type/developer/feed/` → redirects to
  `https://jobspresso.co/remote-software-jobs/` (HTML). Its "Latest remote
  jobs" block lists the 20 newest software jobs: title, company, region,
  date. 9 of 20 were US; about 4 were software engineering. That's
  **~2–3 a day**, almost all from companies with public ATS boards.

## Risks and solutions

Not built. If we want these companies, add their boards to the Greenhouse /
Lever / Ashby company lists instead.

## Plan

None.

## References

| Link | What | Checked |
|---|---|---|
| <https://jobspresso.co/feed/job_feed/> | 10 items | 2026-12-10 |
| <https://jobspresso.co/remote-software-jobs/> | 20 newest software jobs in HTML | 2026-12-10 |
