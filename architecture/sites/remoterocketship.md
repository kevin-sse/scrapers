# remoterocketship (Remote Rocketship)

| | |
|---|---|
| Status | **live through the browser extension** ([`extension/`](../../extension/)) since 2026-12-23, while the owner's Chrome is open. Plain requests are blocked since at least 2026-12-15: HTTP 403 (a Cloudflare challenge), from GitHub and from a home connection. How often = `interval_hours` of its `Scrapers` row (3) |
| Code | [`extension/rocketship.js`](../../extension/rocketship.js); [`src/scrapers/sources/remoterocketship.py`](../../src/scrapers/sources/remoterocketship.py) is the reference it is tested against, not run |
| Method | pages opened in Chrome; each list page embeds its jobs as JSON (`__NEXT_DATA__` → `props.pageProps.initialJobOpenings`) |
| `job_id` | `rr-` + the site's job id (same ids `job_scraper` wrote, so the merger matches them) |
| Company list needed | no |

## How it's fetched

The list page, newest first, with the filters in the URL (option `url`),
pages 1 to `max_pages` (default 3, 20 jobs each):

```
https://www.remoterocketship.com/remote-jobs/?page=1&sort=DateAdded&locations=United+States
  &jobTitle=Full-stack+Engineer,Backend+Engineer,Frontend+Engineer,Software+Engineer
  &seniority=mid,senior&companySize=1,10-51,200-11,50&posted=1
```

`posted=1` is the site's "last 24 hours" filter: if Chrome stays closed for more
than a day, older jobs are missed. A search recorded in the extension replaces
this address.

## What the site gives

| Jobs column | Field | Notes |
|---|---|---|
| `title` | `roleTitle` | |
| `job_url` | `url` when it's the company's own posting, else the site's page | `url` is the company's ATS posting for about half the jobs |
| `apply_links` | `url`, then `…/publicjobs/company/{company.slug}/jobs/{slug}/` | |
| `company`, `company_url` | `company.name`, `company.homePageURL` | `company_url` is blank without a home page |
| `location`, `work_mode` | `location`, `locationType` | |
| `posted_at` | `created_at` | US Central date |
| `salary` | `salaryRange` (`min`, `max`, `currencyCode`, `salaryType`) | e.g. `120k–145k USD per year` |
| description (flags) | `jobDescriptionSummary` | only a summary is on the list page |

Unused but useful later: `locationCountries`, `techStack`, `salaryEstimate`,
`company.employeeRange`, `company.foundedYear` (company size gate).

## Quirks and changes

- Its [terms](https://www.remoterocketship.com/terms) (section 5, updated
  2026-09-22, read 2026-12-23) say: "Scraping the Platform, running automated
  browser sessions, or performing request bursts that mimic scraping is
  prohibited."

- If the page stops carrying `__NEXT_DATA__`, the run fails with "page
  changed" and the site shows `error`; GitHub emails you.
- If plain HTTP stops working, the fetch fails visibly.

## History

- 2026-12-04: `job_scraper` (Playwright) started by the Apps Script timer.
- 2026-12-05: rows switched to the scraper contract.
- 2026-12-07: moved into `scrapers` over plain HTTP; the `remoterocketship`
  row's `sheet` now points at the scrapers sheet (its old `Rocketship` sheet
  keeps the history, fully merged first); `job_scraper`'s workflow turned off.
- 2026-12-21: row turned off; plain requests get a Cloudflare challenge.
- 2026-12-23: the site moved its search to `/remote-jobs/` and added `posted`.
- 2026-12-23: read by the browser extension, every 3 h (merger repo, D44).
- 2026-12-29: the old `job_scraper` repo was deleted.
