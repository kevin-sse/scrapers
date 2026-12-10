# dailyremote (DailyRemote)

| | |
|---|---|
| Status | researched 2026-12-10 — verdict: **OWNER** (terms forbid automated access) |
| Method | HTML job cards on `https://dailyremote.com/remote-software-development-jobs` (30 per page) plus an `ItemList` JSON-LD with url + title |
| `job_id` | `dr-` + the card's `data-id` |
| Company list needed | no |

## What the site is

A large remote-job aggregator (Rapidr, Inc.). The software category reported
"Showing 45,898 jobs". Jobs are tagged by country, experience and salary,
partly by its own AI ("Salary data … is estimated using automated methods").
Some jobs sit behind a paid tier ("Unlock Hidden Remote Jobs").

**Unique value vs our sources:** low to medium. Very high volume, but it is
an aggregator of the same company postings we get from ATS boards and other
aggregators, and cards carry no company name.

## Access

- **robots.txt** (`User-agent: *`): disallows only `/apply/`,
  `/resume-builder/`, `/premium/checkout`. List pages allowed.
- **Terms** (<https://dailyremote.com/terms>, last updated 2026-09-21),
  §12 Prohibited Conduct: "You agree not to: … Scrape, crawl, or use
  automated means to access the Site without written permission."
- **Bot protection seen:** Cloudflare in front, no challenge; 4 requests,
  all 200.
- **Login:** not needed for list pages. No RSS feed or API found.

## How it would be fetched

```
GET https://dailyremote.com/remote-software-development-jobs
```

- 30 `<article class="lst-card" data-id="…">` cards. Fields: title, job page
  link `/remote-job/<slug>-<id>`, job type, relative age
  (`data-posted="47 mins ago"`), country pill ("United States",
  "United States, Canada", "Worldwide"), experience or salary pill, summary,
  tags. **No company name and no absolute date** on the card.
- `ItemList` JSON-LD in the head: position, url, name only.
- Apply goes through `/apply/…`, which robots.txt disallows; the company
  link would need the job page (one request per job, not checked).
- US filter: country pill text. A `/remote-jobs-in-united-states` page exists
  (all categories); no combined software + US page was found.
- **Volume:** all 30 cards were "47 mins ago"; a page reaches back less than
  an hour. About 7 of 30 were US-eligible. Matching volume is likely in the
  hundreds per day (estimate; not measurable from one page).
- **Interval:** would need hourly polling plus paging to keep up.

## Risks and solutions

| Risk | Handling |
|---|---|
| Terms forbid scraping without written permission | Owner decision; or ask DailyRemote for permission |
| One page covers under an hour | Paging needed; raises request count |
| No company name, relative dates only | Job page per job, or merger matches on title only (weak) |

## Plan

Not planned unless the owner approves. If approved: adapter **HTML cards**,
effort **M** (paging + relative dates + job-page fetch for company).
Fixture: `tests/fixtures/dailyremote.html`, from the URL above (ItemList
trimmed to 5, first 5 cards inside their `lst-feed` container).

## References

| Link | What | Checked |
|---|---|---|
| <https://dailyremote.com/robots.txt> | list pages allowed | 2026-12-10 |
| <https://dailyremote.com/terms> | §12 bans scraping (updated 2026-09-21) | 2026-12-10 |
| <https://dailyremote.com/remote-software-development-jobs> | 30 cards, 45,898 total | 2026-12-10 |
