# venturefizz (VentureFizz)

| | |
|---|---|
| Status | built 2026-12-10, owner-approved (D42); **row off**: after four research requests faster than its `Crawl-delay: 10`, the site's firewall (Cloudflare in front of WP Engine) answered every request with "Sorry, you have been blocked". Per D36 we do not work around it. Turn the row on (every 12 h) only if one plain request on a later day returns 200 |
| Method | WordPress REST API (core, no key): `/wp-json/wp/v2/job_listing`; RSS per category as a fallback |
| `job_id` | `vf-` + the WordPress post id, unless the job's ATS id applies (D14) |
| Company list needed | no |

## What the site is

A Boston tech-community site with a job board (WordPress + WP Job Board Pro).
Jobs are posted for Boston-area startups and scale-ups (Snyk, Rapid7,
Toast-style companies) and many link out to the company's ATS.

- Volume: the newest 100 listings were posted 2026-12-07 to 12-10 (**~30–40
  a day, all roles**). Of those 100: 27 tagged Remote, 15 Software
  Engineering. So roughly **1–2 remote SWE jobs a day**. The API reports
  1,696 listings in total (includes older ones).
- Unique value: low to medium. Jobs link to the company's own ATS
  (`_job_apply_url`, e.g. Rippling, Workable, Greenhouse), so most are
  readable directly once the company is known. **Best use: company-discovery
  source** for small Boston startups, feeding `_companies`
  (see [company-discovery.md](../company-discovery.md)).

## Access

- `robots.txt`: `User-agent: *` disallows only `/wp-admin/`, with
  `Crawl-delay: 10`. Sitemaps listed.
- Terms (<https://venturefizz.com/venturefizz-terms-of-service/>, §4(f)): you
  may not "use manual or automated software, devices, or other processes to
  “crawl”, “scrape” or “spider” any page ... to copy, obtain, propagate,
  distribute or misappropriate any information or other content from such
  website". §4(g): may not "distribute or otherwise make available any
  information or other content obtained through the Service to any third
  party". → **owner decision** (D32/D34 pattern).
- Bot protection: none seen; all requests got 200.
- Login: not needed to read jobs or apply links.

## How it would be fetched

- `GET https://venturefizz.com/wp-json/wp/v2/job_listing?per_page=100`
  (newest first). Headers give `X-WP-Total` and `X-WP-TotalPages`; page with
  `&page=N`. Filter server-side with the taxonomy ids:
  `&job_listing_type=86` (Remote) and `&job_listing_category=<id>` (Software
  Engineering; look up ids once at `/wp-json/wp/v2/job_listing_category`).
  This is WordPress' standard public API; the site does not document it.
- Fields per job: `id, date, date_gmt, modified, link, title.rendered,
  content.rendered, job_listing_type, job_listing_category, class_list`, and
  `metas`: `_job_apply_type ("external"), _job_apply_url (company ATS,
  ?source=VentureFizz), _job_address ("Remote" or city), _job_type
  ({"86":"🏠 Remote"}), _job_employer_name, _job_employer_url,
  _job_expiry_date, _job_filled, job-ats-id`.
- Posted date: `date_gmt`. Remote: type 86 / `_job_address`. US: the site is
  US (mostly Massachusetts); no country field.
- Job pages also carry schema.org `JobPosting` JSON-LD (`datePosted`,
  `jobLocation`, `baseSalary`) and the external Apply link.
- RSS fallback: `/job-category/software-engineering/feed/` (11 items, not in
  date order).
- Window: one page of 100 covers ~3 days. Suggested interval: 12–24 h, one
  request per run (respects `Crawl-delay: 10`).

## Risks and solutions

| Risk | Solution |
|---|---|
| Terms forbid crawling and redistribution | Owner decision; if yes, same rules as D34: public data only, at most twice a day, stop if blocked |
| REST API is undocumented for this site; could be turned off | Fall back to the category RSS or JSON-LD on job pages; `used_fields` check fails the run visibly |
| Low SWE volume | Use as discovery source; cost is one request a day |
| `_job_apply_url` carries `?source=VentureFizz` | Strip tracking params before matching ATS ids |

## Plan

- Adapter type: **API** (WordPress REST) or **discovery-source**.
- Effort: **S**.
- Done when: one request returns the newest remote SWE listings with
  `_job_apply_url`; jobs map to `vf-{id}` (or the ATS id); window recorded
  from `date_gmt`; ATS links reach `discovery.py`.

## References

| Link | What | Checked |
|---|---|---|
| <https://venturefizz.com/robots.txt> | allows all but `/wp-admin/`, crawl-delay 10 | 2026-12-10 |
| <https://venturefizz.com/venturefizz-terms-of-service/> | §4(f) no crawl/scrape/spider | 2026-12-10 |
| <https://venturefizz.com/wp-json/wp/v2/job_listing?per_page=100> | REST API, 1,696 total | 2026-12-10 |
| <https://venturefizz.com/job-category/software-engineering/feed/> | RSS, 11 items | 2026-12-10 |
| <https://venturefizz.com/jobs/> | list page (HTML) | 2026-12-10 |
