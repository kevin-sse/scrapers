# djangojobs (DjangoJobs.net)

| | |
|---|---|
| Status | **live** since 2026-12-10, every 48 h (`sources/djangojobs.py`); row criteria `{"accept_unknown_country": false}` |
| Method | RSS with job fields: `https://djangojobs.net/feed.xml` |
| `job_id` | `dj-net-` + the number in `guid` (`https://djangojobs.net/jobs/id/<n>`) |
| Company list needed | no |

## What the site is

An independent board for Django (Python web framework) jobs, "© 2012–2026",
not affiliated with the Django Foundation. Listings look reviewed ("Listings
shown here passed Django requirement review") and many are taken from
company ATS boards (Rescale, UiPath, Loopio, Octopus Energy).

**Unique value vs our sources:** small. A few Django / Python shops we don't
list (Norm, Ailytics, Camden Kelly Staffing, Beghou), plus a structured
`work_mode` field. Many companies are on Greenhouse / Lever already.

## Access

- **robots.txt:** `User-agent: *` `Allow: /`; disallows `/api/`,
  `/dashboard`, `/login`, `/signup`, password pages. `/feed.xml` is allowed.
- **Terms** (<https://djangojobs.net/terms>, "Last updated: October 9,
  2026"): a short page about listings and guarantees. No clause on automated
  access, bots or scraping. The home page advertises the feed
  (`<link rel="alternate" type="application/rss+xml">`) and the feed carries
  its own `job:` namespace, so it is meant for machine reading.
- **Bot protection seen:** none (5 requests, all 200). **Login:** none.

## How it would be fetched

```
GET https://djangojobs.net/feed.xml      (tested, 100 items, 610 KB)
```

- Fields per `<item>`: `title` ("<role> at <company>"), `link`, `guid`
  (`/jobs/id/<n>`), `pubDate`, `category` (several), `description` (full
  HTML), and in the `https://djangojobs.net/ns/jobs/1.0` namespace:
  `apply_url` (the djangojobs page, not the company's), `company`,
  `location`, `work_mode` (`remote` / `hybrid` / `on-site`),
  `employment_type`, `rust_requirement` (holds "required"; looks like a
  field name shared with a sister site — don't rely on it). No salary field.
- Remote/US: `work_mode == "remote"` and `location` such as "United
  States", "US - Remote", "North America", "Global". Of 100 items: 20
  remote, 45 hybrid, 35 on-site.
- Volume: the 100 items span 2026-11-30 to 2026-12-10, but 64 of them came
  in a burst on 11-30 to 12-02; since then about 2–3 new items a day. About
  7 of the 100 were remote, US-eligible software roles: roughly **0.5 a
  day**.
- Window: one request reaches back ~10 days.
- Interval: every 48 h (well inside the window). The 610 KB response is
  large for the yield; that is the main cost.

Fixture: `tests/fixtures/djangojobs.xml` (first 5 items of the feed, whole
items).

## Risks and solutions

| Risk | Handling |
|---|---|
| Large feed (full descriptions) for few jobs | Poll every 48 h |
| Locations are free text | Title + location filters in the run loop |
| Overlap with ATS boards | Merger dedupes |

## Plan

- Adapter: **RSS** with namespace fields. Effort: **S**. Low priority.
- Done when: one run reads 100 items; only `work_mode=remote` with a
  US-eligible location passes.

## References

| Link | What | Checked |
|---|---|---|
| <https://djangojobs.net/robots.txt> | allows all but `/api/` and account pages | 2026-12-10 |
| <https://djangojobs.net/terms> | no automation clause (updated 2026-10-09) | 2026-12-10 |
| <https://djangojobs.net/feed.xml> | 100 items, `job:` fields | 2026-12-10 |
| <https://djangojobs.net/remote-django-jobs> | remote list page | 2026-12-10 |
