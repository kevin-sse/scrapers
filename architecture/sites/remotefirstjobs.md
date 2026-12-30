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

- **RSS page** (<https://remotefirstjobs.com/rss>): "Every job category and
  skill on Remote First Jobs has its own RSS feed. Use them to fill your job
  board, power your aggregator, or stay ahead of the competition in your
  content reader."
- **Free JSON API** (<https://remotefirstjobs.com/jobs-api>):
  `GET /api/search-jobs?query=&category=&page=0..4`, "No key and no
  sign-up", 100 jobs a page, with `locations` and salary fields, but jobs
  arrive "24 hours after they go live". Not
  called.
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
- `company_url` = `hiringOrganization.sameAs` in the job page's data (a link or
  a list; some companies have only the site's own page there: left blank).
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

## Plan

- Adapter: **RSS** (same shape as `wwr`). Effort: **S**.
- Done when: one run reads 100 items; engineering titles pass;
  `job_id` stable across runs.
- Fixture: `tests/fixtures/remotefirstjobs.xml`, from the URL above, first 5
  items, descriptions cut to 3,000 characters.

## References

| Link | What | Checked |
|---|---|---|
| <https://remotefirstjobs.com/rss> | feed list | 2026-12-10 |
| <https://remotefirstjobs.com/jobs-api> | free API docs | 2026-12-10 |
| <https://remotefirstjobs.com/rss/jobs/software-development.rss> | 100 items, ~10.5 h | 2026-12-10 |
