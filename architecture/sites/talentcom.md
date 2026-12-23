# talentcom (Talent.com)

| | |
|---|---|
| Status | researched 2026-12-10 — verdict: **readable, not built**. Recommendation: **don't build**: low-quality re-aggregation |
| Method | plain HTTP; search page embeds jobs in the Next.js RSC payload (`"jobs":[…]`) plus a JSON-LD `ItemList` of job URLs |
| `job_id` | `tal-` + `id` |
| Company list needed | no |

## What the site is

A large job aggregator (formerly Neuvoo). It pulls ads from other boards
and ATS feeds and sells clicks: each job carries `system_feedcode`,
`IsPPC`, `ppc`, and many `source_link`s point to ZipRecruiter or other
aggregators. The remote "software engineer" search mixes on-site jobs
("Orem, Utah", "Huntsville, AL") with remote ones and shows jobs "Last
updated: 30+ days ago".

**Unique value vs our sources:** low. It mostly re-lists LinkedIn/Indeed/
ZipRecruiter ads (we get LinkedIn and Indeed through TheirStack) and adds
paid-click noise.

## Access

- **Login:** none to view.

## How it would be fetched

```
GET https://www.talent.com/jobs?k=software+engineer&l=Remote
```

- 20 jobs per page. Fields per job: `id, source_title, distilled_title,
  source_link` (often another aggregator), `enrich_company_name,
  enrich_geo_country` (`us`), `enrich_geo_remote` (`country` = remote
  in-country), `enrich_jobtype, enrich_salary_min/max/currency,
  system_date_found` (ISO), `enrich_soc_onetsoc_code`, PPC fields.
- `job_url` = `https://www.talent.com/view?id={id}`; apply goes through
  the `/redirect`.
- Remote/US: keep `enrich_geo_remote` set and `enrich_geo_country == us`.
- Volume: not measured; sort is relevance, and dates on page 1 ranged from
  hours to 30+ days. Window: unknown. Interval if ever built: 12 h.

## Risks and solutions

| Risk | Handling |
|---|---|
| Re-listed ads, paid clicks, stale jobs | Would need strict `enrich_geo_remote` + date filters; dedupe would drop most |
| Apply link is a redirect | Use `source_link` or the `/view` page |

## Plan

- Not planned. If built: **page-json** (RSC), effort **M**.
- Fixture: `tests/fixtures/talentcom.html` — from
  `https://www.talent.com/jobs?k=software+engineer&l=Remote`: the JSON-LD
  list as served and the RSC row with `jobs` cut to 5 of 20.

## References

| Link | What | Checked |
|---|---|---|
| <https://www.talent.com/jobs?k=software+engineer&l=Remote> | 20 jobs in RSC payload | 2026-12-10 |
