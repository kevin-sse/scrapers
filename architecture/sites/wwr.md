# wwr (We Work Remotely)

| | |
|---|---|
| Status | **planned**, roadmap step 2 |
| Code | `src/scrapers/sources/wwr.py` (not built) |
| Method | RSS feed per category, no key |
| Company list needed | no |

## How it's fetched

`GET https://weworkremotely.com/categories/remote-programming-jobs.rss`
answered 200 on 2026-12-03. The other categories have their own feeds.

To check before building: the fields in each item (title is usually
`Company: Title`), how many items the feed holds (this sets the window),
the terms of use, and an id to use for `job_id`.
