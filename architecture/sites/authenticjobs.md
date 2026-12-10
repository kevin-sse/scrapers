# authenticjobs (Authentic Jobs)

| | |
|---|---|
| Status | researched 2026-12-10 — verdict: **SKIP** (low volume, duplicates our ATS boards) |
| Method | RSS: `https://authenticjobs.com/job-feed.xml` |
| Company list needed | no |

## What the site is

A long-running board (since 2005) for "designers, developers, and creative
pros". The feed now mostly carries jobs from large tech companies.

**Unique value vs our sources:** none. The 39 feed items (2026-07-15 to
2026-12-07) are from Reddit, Stripe, Squarespace, Twitch, Databricks,
Supabase, Figma, Cloudflare, Pinecone, Langchain and similar, which we read
on Greenhouse / Ashby. About 13 are software roles: roughly 0.1 a day.

## Access

- **robots.txt:** `User-agent: *` `Allow: /`; disallows `/admin/`,
  `/post/edit/`. Named AI bots allowed. Sitemaps include `job-sitemap.xml`.
- **Terms** (<https://authenticjobs.com/terms/>): no clause on automated
  access, bots or scraping found; they cover accounts, content and
  copyright.
- **Bot protection seen:** none (3 requests, all 200). **Login:** none.

## How it would be fetched

```
GET https://authenticjobs.com/job-feed.xml      (tested, 39 items, 27 KB)
```

- Fields: `title` ("<role> at <company>"), `link`/`guid`
  (`/job/<id>/<slug>/`), `pubDate`, `description` (short excerpt). No
  location, remote flag or salary; those would need one job page per item.

## Risks and solutions

Not built.

## Plan

None.

## References

| Link | What | Checked |
|---|---|---|
| <https://authenticjobs.com/robots.txt> | allows all | 2026-12-10 |
| <https://authenticjobs.com/terms/> | no automation clause | 2026-12-10 |
| <https://authenticjobs.com/job-feed.xml> | 39 items, 5 months | 2026-12-10 |
