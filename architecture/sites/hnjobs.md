# hnjobs (Hacker News Jobs, YC company posts)

| | |
|---|---|
| Status | researched 2026-12-10 — verdict: **YES** (public documented API, no key). Recommendation: low priority; fold into the existing `hn` adapter rather than a new row |
| Method | Firebase HN API: `GET https://hacker-news.firebaseio.com/v0/jobstories.json`, then `GET /v0/item/{id}.json` per id |
| `job_id` | `hnj-` + the item id |
| Company list needed | no |

## What the site is

`news.ycombinator.com/jobs` lists job posts that YC companies buy as
front-page "job" items ("QuestDB (YC S20) Is Hiring a Core Database
Engineer"). Each item is a title plus a link to the company's own careers
page (or, rarely, a text body). This is a different feed from the monthly
"Who is hiring?" threads that `hn` already reads.

## Access

- **API:** the Firebase HN API is HN's official, documented public API
  (<https://github.com/HackerNews/API>; docs not re-read in this check):
  no key. `jobstories.json` returned 31 ids on 2026-12-10.
- **robots.txt** (news.ycombinator.com): `Crawl-delay: 30`; `/jobs` is not
  disallowed. Not relevant when only the Firebase host is used.
- **Terms:** HN's API is published for public use; no scraping clause
  applies to it. The HTML page is not needed.
- **Bot protection seen:** none. 4 calls → 200 (2 Firebase, 1 HTML page,
  1 robots.txt).
- **Login:** none.

## How it would be fetched

```
GET https://hacker-news.firebaseio.com/v0/jobstories.json      -> [50807128, ...]
GET https://hacker-news.firebaseio.com/v0/item/50807128.json   -> one job
```

- Item fields: `id, by, time` (Unix seconds), `title, url`, sometimes
  `text`, `score, type: "job"`. No company, location, remote or salary
  field: company and location must be parsed from the title
  (`<Company> (YC <batch>) Is Hiring … (<City>)`).
- Apply URL = `url` (company careers page); `job_url` =
  `https://news.ycombinator.com/item?id={id}`.
- Remote/US: only from title or text words; most posts are on-site
  (SF, NYC, London) or say nothing.
- Volume: the 31 ids span 2026-10-17 → 2026-12-08, about 0.6 posts a day
  for all roles; software posts about 0.3 a day; remote US software
  well under 0.1 a day.
- Window: one `jobstories` call reaches back about 7 weeks. Interval: 24 h;
  only new ids need an item call (about 1 a day).

## Risks and solutions

| Risk | Handling |
|---|---|
| No structured company/location/remote fields | Parse the title; keep only posts whose title or text says remote; the run loop's title filter does the rest |
| Very low volume | Add as an extra read inside `hn` (same domain, same prefix family), not a separate scheduled row |
| Overlap with YC discovery and `ycjobs` | Merger dedupes by company + title |

## Plan

- Adapter: **API** (JSON). Effort: **XS** (shares `hn` HTTP helpers).
- Done when: one run reads `jobstories`, calls items only for unseen ids,
  and emits jobs with `posted` from `time`.
- Fixtures: `tests/fixtures/hnjobs.json` (the `jobstories.json` response,
  trimmed to 5 ids) and `tests/fixtures/hnjobs_item.json` (item 50807128),
  both from the URLs above.

## References

| Link | What | Checked |
|---|---|---|
| <https://github.com/HackerNews/API> | official API docs (not re-read; item fields taken from live responses) | 2026-12-10 |
| <https://hacker-news.firebaseio.com/v0/jobstories.json> | 31 job ids | 2026-12-10 |
| <https://news.ycombinator.com/robots.txt> | `Crawl-delay: 30`; `/jobs` not disallowed | 2026-12-10 |
| <https://news.ycombinator.com/jobs> | 30 posts, newest 2026-12-08, oldest shown 2026-10-17 | 2026-12-10 |
