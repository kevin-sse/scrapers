# indexventures (Index Ventures startup jobs)

| | |
|---|---|
| Status | researched 2026-12-10 — **YES** (robots allow, no automated-access clause) but **low priority**: no jobs in the list page; only a sitemap plus one page per job |
| Method | sitemap diff + JSON-LD `JobPosting` on each new job page |
| `job_id` | `idx-` + the job URL path (`{company}/{slug}`) |
| Company list needed | no |

## What the site is

Index Ventures' own board: "9,497 openings across our network". The list
page `/startup-jobs/` is a template filled in the browser from a search
index (`result._source…`), so it carries no jobs.

## Access

- **robots.txt** (<https://www.indexventures.com/robots.txt>): `User-agent: *`;
  disallows only `*.pdf$` and two landing pages. Sitemap index lists
  `/sitemap-jobs.xml`.
- **Terms** (<https://www.indexventures.com/disclaimer/>, "Disclaimers &
  Disclosures"): "The content on this site – including trademarks, logos,
  photos, descriptions and other original material – should not be
  reproduced without our prior written consent." No clause on robots or
  automated access.
- **Bot protection seen:** none; 6 requests → 200.

## How it would be fetched

```
GET https://www.indexventures.com/sitemap-jobs.xml        (1.6 MB, 7,404 job URLs)
GET https://www.indexventures.com/startup-jobs/{company}/{slug}/   (new URLs only)
```

- `lastmod` is a refresh time, not a posted date (4,818 URLs changed in 24 h),
  so new jobs = URLs not seen in the previous run.
- Filter candidate URLs by slug (about 2,075 slugs look like engineering
  roles), then fetch each new one. Remote/US can only be judged from the job
  page.
- Job page JSON-LD `JobPosting`: `title, datePosted, validThrough,
  employmentType, industry, hiringOrganization {name, url}, jobLocation[]
  {addressLocality, addressRegion, addressCountry}`, full `description`. No
  remote flag seen on the sample (`jobLocationType` absent), no ATS link
  (`directApply: true`), no company size or stage.

## Risks and solutions

| Risk | Handling |
|---|---|
| One request per new job | Cap new-job fetches per run (e.g. 50, 10 s apart); daily run |
| No remote flag | Text check on title/description; may miss or misclassify |
| Mostly large companies (e.g. Datadog) already on our ATS boards | Low added value; build last |

## Plan

- Adapter: **sitemap + JSON-LD** (new type). Effort: **M**. Not
  recommended until the page-json boards are live.
- Fixture: `tests/fixtures/indexventures.html` — JSON-LD from
  `https://www.indexventures.com/startup-jobs/datadog/senior-software-engineer-4/`
  (2026-12-10), description cut to 300 characters, breadcrumb removed.

## References

| Link | What | Checked |
|---|---|---|
| <https://www.indexventures.com/robots.txt> | allows job pages | 2026-12-10 |
| <https://www.indexventures.com/disclaimer/> | "should not be reproduced without our prior written consent" | 2026-12-10 |
| <https://www.indexventures.com/sitemap-jobs.xml> | 7,404 job URLs | 2026-12-10 |
| <https://www.indexventures.com/startup-jobs/> | no jobs in HTML | 2026-12-10 |
