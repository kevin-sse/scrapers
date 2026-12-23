# dice (Dice)

| | |
|---|---|
| Status | researched 2026-12-10 — verdict: **readable, not built** |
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
  the `/apply-redirect`).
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
| Staffing-agency spam and duplicates | Title filter; merger dedupe by company + title |
| RSC payload format changes often | Missing `jobList` → `changed` status |

## Plan

- Adapter: **page-json** (RSC row parse). Effort: **M**.
- Done when: one run returns remote US jobs with
  `postedDate` and `companyName`.
- Fixture: `tests/fixtures/dice.html` — the RSC row with `jobList` from the
  URL above, `data` cut to 5 of 30.

## References

| Link | What | Checked |
|---|---|---|
| <https://www.dice.com/jobs?filters.workplaceTypes=Remote&countryCode=US&filters.postedDate=ONE&q=software> | 227 remote jobs today | 2026-12-10 |
