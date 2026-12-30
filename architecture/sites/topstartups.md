# topstartups (TopStartups.io)

| | |
|---|---|
| Status | **live** since 2026-12-10, every 24 h (`sources/topstartups.py`), one request per title phrase |
| Method | plain HTTP; server-rendered HTML job cards on a filtered list page |
| `job_id` | `ts-` + the card's number (from its `collapseExample<n>` element) |
| Company list needed | no |

## What the site is

A curated board of jobs at VC-funded startups ("26,875 jobs", "Updates
daily"). Each card shows company, title, location, years of experience,
"Posted: N days ago", company size, investors and last round, and an
**Apply** button that links straight to the company's ATS posting
(`jobs.ashbyhq.com/...`, Greenhouse, Lever).

**Unique value vs our sources:** low to medium. The apply links are ATS
boards we can already read when the company is on our lists; the value is
discovery of funded startups we don't list (feed their ATS slugs to
company discovery) plus funding/size metadata.

## Access

- **Login:** none to view; apply goes to the company's ATS.

## How it would be fetched

```
GET https://topstartups.io/jobs/?role=software+engineer&job_location=Remote
```

- Filters (form `GET` fields): `role` (free-text title search),
  `job_location` (free text, `Remote` works), `yoe`, `startup__markets`,
  `startup__company_size`, `startup__name`.
- Result: `<p id="count_results">565 jobs</p>`, 12 cards per page, newest
  first. Card fields: company (logo link), title (`id="job-title"`),
  location text (e.g. "Remote - US", "Remote - Canada Only",
  "Remote, Arizona, United States, AMER"), "Experience: 8+ years",
  "Posted: 2 days ago" (relative only), size, investors, funding round,
  valuation, apply URL (`id="apply-button"`), HQ.
- `company_url` = the link around the company name (first
  `id="startup-website-link"`; the title's link has the same id).
- No salary field.
- Remote/US: `job_location=Remote` keeps remote; drop "Canada Only",
  "India", "EMEA"-style locations in the shared location filter.
- Extra queries: `role=backend`, `role=frontend`, `role=devops`,
  `role=data engineer` each cost one request.
- Volume: the 12 newest remote "software engineer" cards spanned 2–11 days
  → about 1–2 matching jobs a day.
- Window: one request ≈ 10 days. Interval: 24 h.

## Risks and solutions

| Risk | Handling |
|---|---|
| Posted date is relative ("2 days ago") | Convert at fetch time; day precision is enough |
| Only 12 cards, one page read | 24 h interval is well inside a ~10-day window; add role queries for breadth |
| No job id | Hash the apply URL; it is the ATS posting URL and stable |
| Overlap with our ATS boards | Merger dedupes; send new ATS slugs to discovery |
| Markup change | Missing `job-title`/`apply-button` → `changed` status |

## Plan

- Adapter: **HTML cards**. Effort: **S**.
- Done when: one run per role phrase returns ≤12 jobs with apply URL and a
  posted date; non-US remote locations are filtered out.
- Fixture: `tests/fixtures/topstartups.html` — first 5 cards of
  `https://topstartups.io/jobs/?role=software+engineer&job_location=Remote`
  (scripts, nav and filter form removed).

## References

| Link | What | Checked |
|---|---|---|
| <https://topstartups.io/jobs/?role=software+engineer&job_location=Remote> | 565 jobs, 12 cards | 2026-12-10 |
