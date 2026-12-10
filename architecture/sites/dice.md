# dice (Dice)

| | |
|---|---|
| Status | researched 2026-12-10 — verdict: **OWNER** (search page reachable; terms forbid robots) |
| Method | plain HTTP; search page embeds the job list as JSON in the Next.js RSC payload (`self.__next_f.push`, object `jobList`) |
| `job_id` | `dice-` + `guid` |
| Company list needed | no |

## What the site is

The largest US tech-only job board. Many listings are contract or
"Third Party" roles from staffing firms; direct employers post too.

**Unique value vs our sources:** medium. Big US-remote software volume
(227 remote "software" jobs posted in one day), but heavy on staffing
firms and contract work, and many duplicate postings (one agency posted 10
near-identical "Remote Software Engineer" jobs on one page).

## Access

- **robots.txt** (`User-agent: *`): `Allow: /jobs`, `Allow: /job-detail`;
  disallows `/jobs?q*`, `/jobs/?q*`, `/job`, `/jobsearch/`, `/rss/`,
  `/feed/`, `/apply-redirect*`. A search URL must therefore not start
  with `?q=` (the one tested starts with `?filters.workplaceTypes=`); this
  follows the letter of robots, not clearly its intent.
- **Terms** (<https://www.dice.com/about/terms-and-conditions>, "LAST
  UPDATED: 12/03/2025"): users may not "j) Use any search engine,
  software, tool, … agent or other device or mechanism, including without
  limitation browsers, spiders, robots, avatars, or intelligent agents …
  that is not approved by Dice to navigate, search or store information
  from the Site"; and "aa) Use any robot, spider, site search/retrieval
  application, or other manual or automatic device or process to retrieve,
  index, "data mine," or in any way reproduce or circumvent the
  navigational structure or presentation of the Site or its contents."
  No public API found. The page data names an internal
  `/v1/dice/jobs/search` endpoint; it is not to be called.
- **Bot protection seen:** none. 3 requests → 200.
- **Login:** not needed to view; "Apply" goes to a Dice login for
  `applyType: Internal` jobs.

## How it would be fetched

```
GET https://www.dice.com/jobs?filters.workplaceTypes=Remote&countryCode=US&filters.postedDate=ONE&q=software
```

- `jobList.meta`: `totalResults: 227`, `pageSize: 30`, `pageCount: 8`,
  facets (postedDate Today 227 / 3 days 529 / 7 days 909).
- Job fields: `id, guid, title, companyName, detailsPageUrl, jobLocation`
  (`displayName`, `state`, `country`), `postedDate, modifiedDate`
  (ISO), `salary` (free text, e.g. "$35/hr on W2"), `summary,
  employmentType` ("Contract, Third Party"), `employerType, easyApply,
  isRemote, workplaceTypes, willingToSponsor`.
- Apply URL: `detailsPageUrl` (Dice page; external apply links are behind
  the disallowed `/apply-redirect`).
- Remote/US: `filters.workplaceTypes=Remote&countryCode=US`; drop
  `workplaceTypes` that also contain On-Site.
- Paging: `page=2…8` would be needed for one day; default sort is
  relevance. Volume: ~227 posted per day for `q=software` (≈100–150 after
  the title filter and dedupe).
- Window: one request = 30 of a day's ~227. Interval if approved: 6 h with
  `postedDate=ONE` and 3–4 pages.

## Risks and solutions

| Risk | Handling |
|---|---|
| Terms ban robots outright | Owner decision required |
| robots `Disallow: /jobs?q*` | Keep `q` out of first position, or drop `q` and rely on filters; owner to judge |
| Staffing-agency spam and duplicates | Title filter; merger dedupe by company + title |
| RSC payload format changes often | Missing `jobList` → `changed` status |

## Plan

- Adapter: **page-json** (RSC row parse). Effort: **M**.
- Done when: owner approves; one run returns remote US jobs with
  `postedDate` and `companyName`.
- Fixture: `tests/fixtures/dice.html` — the RSC row with `jobList` from the
  URL above, `data` cut to 5 of 30.

## References

| Link | What | Checked |
|---|---|---|
| <https://www.dice.com/robots.txt> | `Allow: /jobs`; `Disallow: /jobs?q*` | 2026-12-10 |
| <https://www.dice.com/about/terms-and-conditions> | clauses j) and aa) (updated 2025-12-03) | 2026-12-10 |
| <https://www.dice.com/jobs?filters.workplaceTypes=Remote&countryCode=US&filters.postedDate=ONE&q=software> | 227 remote jobs today | 2026-12-10 |
