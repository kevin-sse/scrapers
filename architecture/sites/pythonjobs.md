# pythonjobs (Python.org Job Board)

| | |
|---|---|
| Status | researched 2026-12-10 — verdict: **SKIP** (about 1 matching job a week) |
| Method | RSS: `https://www.python.org/jobs/feed/rss/` |
| Company list needed | no |

## What the site is

The Python Software Foundation's job board. Employers submit jobs, which
are reviewed by volunteers. Mostly small companies and research groups.

**Unique value vs our sources:** real but tiny. Companies here (Pandalogic,
TGScope, Odette Technologies, HFT Architecture) are rarely on our boards,
but volume is very low and many jobs are outside the US.

## Access

- **robots.txt:** `User-agent: *` disallows only `/~guido/orlijn/` and
  `/webstats/`; HTTrack, puf, MSIECrawler and Nutch are blocked by name.
  `/jobs/` and the feed are allowed.
- **Terms:** <https://www.python.org/about/legal/> covers trademarks,
  copyright ("All rights reserved") and licenses. No clause on automated
  access. The site links the jobs RSS feed itself.
- **Bot protection seen:** none (3 requests, all 200). **Login:** none.

## How it would be fetched

```
GET https://www.python.org/jobs/feed/rss/      (tested, 20 items, 47 KB)
```

- Fields: `title` ("<role>, <company>"), `link` (`/jobs/<id>/`), `guid`,
  `description` (first line is the location, e.g. "Remote, United States",
  then the full text). **No `pubDate`**; the date is only on the HTML list
  (`<time datetime=…>` under "Posted:").
- The 20 items run from job 8135 to 8240; on the list page those IDs span
  about September to December 2026, so ~20 jobs in ~3 months. About 10 were
  remote and open to the US (Remote US, North America, Worldwide): **~0.1
  a day**.

## Risks and solutions

Not built.

## Plan

None. If wanted: weekly RSS request, location from the first description
line, first-seen time as the posted date. Effort S.

## References

| Link | What | Checked |
|---|---|---|
| <https://www.python.org/robots.txt> | allows `/jobs/` | 2026-12-10 |
| <https://www.python.org/about/legal/> | legal statements, no automation clause | 2026-12-10 |
| <https://www.python.org/jobs/feed/rss/> | 20 items, no dates | 2026-12-10 |
| <https://www.python.org/jobs/> | list with posted dates | 2026-12-10 |
