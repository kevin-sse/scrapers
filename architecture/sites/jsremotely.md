# jsremotely (JS Remotely, now javascript.jobs)

| | |
|---|---|
| Status | researched 2026-12-10 — verdict: **SKIP** (a few jobs a week) |
| Method | HTML list on `https://javascript.jobs/remote` |
| Company list needed | no |

## What the site is

`jsremotely.com` redirects (301) to `https://javascript.jobs/remote`
(SEOptimer Pte. Ltd.). A JavaScript job board.

**Unique value vs our sources:** very low. The first page of 20 remote jobs
ran from "5D" to "1Y" old; 8 of the 20 were the same Mozilla SpiderMonkey
role repeated. Companies (Mozilla, Northbeam, ClickHouse, Workleap) post on
boards we read.

## Access

- **robots.txt** (<https://javascript.jobs/robots.txt>): `User-agent: *`,
  `Allow: /`.
- **Terms** (<https://javascript.jobs/terms-condition>): placeholder Latin
  text ("Praesent placerat dictum elementum…"); no real terms.
- **Bot protection seen:** none (Apache). `/feed` → 404; no RSS link.
- **Login:** none to browse.

## How it would be fetched (findings)

Server HTML: title, relative age, job type, "Remote", salary when stated,
company, link `/job/<slug>`. 76 pages of history. Matching jobs/day: under 1.

## Plan

None.

## References

| Link | What | Checked |
|---|---|---|
| <https://jsremotely.com/> | 301 → javascript.jobs/remote | 2026-12-10 |
| <https://javascript.jobs/robots.txt> | all allowed | 2026-12-10 |
| <https://javascript.jobs/terms-condition> | placeholder text | 2026-12-10 |
