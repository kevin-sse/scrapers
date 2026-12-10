# wwr (We Work Remotely)

| | |
|---|---|
| Status | **live** 2026-12-07; how often = `interval_hours` of its `Scrapers` row (12). Design: [step2-sites.md](../step2-sites.md) |
| Code | [`src/scrapers/sources/wwr.py`](../../src/scrapers/sources/wwr.py) |
| Method | RSS feed per category, no key |
| Company list needed | no |

## How it's fetched

`GET https://weworkremotely.com/categories/remote-programming-jobs.rss`
answered 200 on 2026-12-03. The other categories have their own feeds.

To check before building: the fields in each item (title is usually
`Company: Title`), how many items the feed holds (this sets the window),
the terms of use, and an id to use for `job_id`.

## Terms: check before building

A search snippet of <https://weworkremotely.com/api-terms-and-guidelines>
reads: "The only We Work Remotely data you may use… is that which is
exposed via our API. Scraping, copying, saving, or storing our data is
strictly prohibited." **Unverified**: Cloudflare blocked every fetch of
the page on 2026-12-04. If it holds, writing WWR jobs to a sheet breaks it. Read
the page in a browser before building this site.

## What the feed gives (2026-12-04)

RSS 2.0, about 25 items. Item tags: `title, link, description, region,
category, guid` (plus dc/media tags). No structured salary, seniority or
clearance fields.

## References

| What | Link | Checked |
|---|---|---|
| API terms | <https://weworkremotely.com/api-terms-and-guidelines> | unverified (2026-12-04, Cloudflare) |
| RSS page | <https://weworkremotely.com/remote-job-rss-feed> | unverified (2026-12-04, Cloudflare) |
