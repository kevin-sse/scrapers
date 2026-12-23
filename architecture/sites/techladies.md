# techladies (Tech Ladies job board)

| | |
|---|---|
| Status | researched 2026-12-10 — verdict: **readable, not built**. Recommendation: **don't build**: few remote SWE jobs, mostly big companies we already cover |
| Method | plain HTTP; Webflow CMS list, server-rendered HTML cards on `/jobs` |
| `job_id` | `tl-` + the job slug (`/jobs/<slug>`) |
| Company list needed | no |

## What the site is

A community for women in tech with a job board of partner and imported
jobs (Amazon, Nike, Stripe, Figma, startups). The `/jobs` page serves 32
cards, all functions mixed (sales, marketing, design, engineering).

**Unique value vs our sources:** low. Some "Featured" partner roles, but
most are large-company postings available on their own ATS boards.

## Access

- **Login:** none to view; apply links go to the employer.

## How it would be fetched

```
GET https://www.hiretechladies.com/jobs
```

- Card fields (`fs-cmsfilter-field`): `title, company, salary`
  ("$200k–$290k / yr"), `type, funding, size`; location text in the
  `is-location` block ("US", "San Francisco"); a hidden full
  `description`; apply URL in a hidden copy element.
- Remote: work policy is a nested slug (`works` collection, e.g.
  `y5M6`) that maps to Hybrid / In-Person / Remote through a
  `nest-source` list on the same page.
- No posted date on the card (the list sorts by a hidden `date` field).
- Paging: Webflow `?<listid>_page=2`; list shows "1 / 17" pages.
- Volume: in the first 32 cards about 3 were remote software roles; under
  1 matching job a day. Interval if ever built: 24 h.

## Risks and solutions

| Risk | Handling |
|---|---|
| No posted date | First-seen time would stand in |
| Remote needs slug mapping | Parse the `works` nest-source list from the same page |

## Plan

- Not planned. If wanted: **HTML cards**, effort **S**.
- Fixture: `tests/fixtures/techladies.html` — from
  `https://www.hiretechladies.com/jobs`: the `works` slug list and the
  first 2 of 32 cards (cards are ~12 KB each, so 2 fit the 40 KB limit).

## References

| Link | What | Checked |
|---|---|---|
| <https://www.hiretechladies.com/jobs> | 32 cards, Webflow CMS | 2026-12-10 |
