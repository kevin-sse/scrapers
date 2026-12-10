# remotefirstjobs (Remote First Jobs)

| | |
|---|---|
| Status | **live** since 2026-12-10, every 4 h (`sources/remotefirstjobs.py`); the feed has no location, so the adapter reads the JobPosting `applicantLocationRequirements` on each job page whose title matches our phrases (~12 pages a run) |
| Method | RSS: `https://remotefirstjobs.com/rss/jobs/software-development.rss` (100 newest jobs); add `devops.rss` if needed |
| `job_id` | `rfj-` + the numeric tail of the job slug (`…-896877`) |
| Company list needed | no |

## What the site is

A one-person aggregator that "monitors 21,000+ companies" and takes jobs
"only from company career pages … never from other job boards". It reported
20,214 open remote jobs. Its sources include Workday and other ATS systems we
don't read (Western Digital, NBCUniversal, Oklo in the sample), as well as
Greenhouse/Lever/Ashby boards we already read.

**Unique value vs our sources:** medium. Overlap with our Greenhouse, Lever,
Ashby and Workable rows and with Himalayas/Jobgether is large, but it adds
companies on ATS systems we don't cover (Workday, iCIMS, SmartRecruiters).

## Access

- **robots.txt** (`User-Agent: *`): disallows `/api/`, `/api/search-jobs`,
  `/_jc/api/`, `/a/`, `/og/`, `/cdn-cgi/`. `/rss/…` is allowed.
- **RSS page** (<https://remotefirstjobs.com/rss>): "Every job category and
  skill on Remote First Jobs has its own RSS feed. Use them to fill your job
  board, power your aggregator, or stay ahead of the competition in your
  content reader." Terms of use there: "Our RSS feeds are free and public. If
  you use them to display jobs on your website or application, please: Credit
  us … Do not submit jobs from our feeds to LinkedIn Jobs, Google Jobs,
  Jooble, or similar platforms."
- **Terms** (<https://remotefirstjobs.com/terms>, updated 2025-11-09): no
  clause on bots or scraping. General clause: "The material may not be
  copied, modified, reproduced, downloaded or distributed … without the
  express prior written permission of Remote First Jobs, unless and except as
  is expressly provided in these Terms". The RSS page is that express
  permission for the feeds.
- **Free JSON API** (<https://remotefirstjobs.com/jobs-api>):
  `GET /api/search-jobs?query=&category=&page=0..4`, "No key and no
  sign-up", 100 jobs a page, with `locations` and salary fields, but jobs
  arrive "24 hours after they go live" and robots.txt disallows the path. Not
  called. Flag for the owner: the site documents it for public use while
  robots blocks it.
- **Bot protection seen:** Cloudflare in front, no challenge. 7 requests, all
  200 except one guessed feed URL (404).
- **Login:** none.

## How it would be fetched

```
GET https://remotefirstjobs.com/rss/jobs/software-development.rss
```

- RSS 2.0, the 100 newest jobs, "updated every 10 minutes". 970 KB (full
  HTML descriptions, ~8 KB each).
- Item fields: `title` ("<job title> at <company>"), `link` (job page on the
  site), `description` (full HTML), `pubDate`, `guid` (job slug, e.g.
  `workday-developer-temporary-remote-us-896877`).
- No location, salary or company field in the feed. Company = text after the
  last " at " in `title`. Apply goes through the job page.
- **Filter:** the "software-development" feed is loose: of 100 items, 52 had
  engineering titles; the rest were tax, sales and people roles at software
  companies. Filter titles with `title_include`. For US: no field; use
  title/description phrases ("Remote - US", "United States", "U.S.") and let
  the merger match to ATS rows. Other feed slugs: `devops`, `python`,
  `golang`, `react`, `data-science`, `ai`; there is no US location feed
  (`/rss/jobs/locations/united-states.rss` → 404).
- **Volume:** 100 items spanned 2026-12-09 22:12 → 2026-12-10 08:46 UTC
  (~10.5 h, ~230/day). About half are engineering; roughly a third of those
  look US-eligible → **~30–40 matching jobs/day** (estimate).
- **Window:** ~10 h. **Interval:** every 4 h, 1 request.

## Risks and solutions

| Risk | Handling |
|---|---|
| No location field | Title/description phrase filter; merger matches to company boards |
| Loose category (non-software jobs) | `title_include` filter, as on other sites |
| Window only ~10 h | Poll every 4 h; `window_h` will show it |
| Large response (~1 MB) | Acceptable at 6 requests a day |
| Feed terms ask for credit and no reposting to Google/LinkedIn/Jooble | We only read it for a private sheet; keep the job page link as `job_url` |

## Plan

- Adapter: **RSS** (same shape as `wwr`). Effort: **S**.
- Done when: one run reads 100 items; engineering titles pass;
  `job_id` stable across runs.
- Fixture: `tests/fixtures/remotefirstjobs.xml`, from the URL above, first 5
  items, descriptions cut to 3,000 characters.

## References

| Link | What | Checked |
|---|---|---|
| <https://remotefirstjobs.com/robots.txt> | `/rss/` allowed, `/api/` disallowed | 2026-12-10 |
| <https://remotefirstjobs.com/rss> | feed list and feed terms of use | 2026-12-10 |
| <https://remotefirstjobs.com/terms> | Terms (updated 2025-11-09) | 2026-12-10 |
| <https://remotefirstjobs.com/jobs-api> | free API docs (path blocked by robots) | 2026-12-10 |
| <https://remotefirstjobs.com/rss/jobs/software-development.rss> | 100 items, ~10.5 h | 2026-12-10 |
