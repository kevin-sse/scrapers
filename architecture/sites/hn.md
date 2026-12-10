# hn (Hacker News "Ask HN: Who is hiring?" as a job source)

| | |
|---|---|
| Status | **live** since 2026-12-10, every 12 h; reads this month's and last month's threads (`threads` option, default 2) |
| Method | public JSON APIs, no key: Algolia HN Search (`hn.algolia.com/api/v1`) for the thread and all its posts in one call; Firebase HN API (`hacker-news.firebaseio.com/v0`) as fallback |
| `job_id` | `hn-` + the comment id (stable, never reused) |
| Company list needed | no (but it shares the HN read with company discovery, `discovery.py` `from_hn`) |

## What the site is

On the first weekday of each month the `whoishiring` account posts "Ask HN:
Who is hiring? (Month Year)". Each top-level comment is one company's post,
by convention a header line `Company | Role | Location | REMOTE/ONSITE |
pay | link`, then free text. Mostly startups and small companies, often
founders posting directly.

**Unique value vs our sources:** medium-high for our target (small
companies). In the December 2026 thread, 171 of 208 posts (82 %) have no
ATS link (Greenhouse, Lever, Ashby, Workable, YC or Wellfound pages): they
point at own careers pages, emails or Notion pages, or have no link (32).
Those jobs mostly reach us from no other source. The 37 posts with ATS
links are covered once discovery adds their boards.

Discovery still mines the same posts for ATS links; both use the shared
`threads()` / `posts()` helpers in `sources/hn.py`.

## How posts become jobs (built)

- Header: the first line split on `|`; posts that use ` – `, ` — `, ` -- `
  or ` - ` instead are split on those. A post with no header (a reply, a
  job seeker, chatter) is skipped, as are "SEEKING WORK" posts.
- Fields are sorted into pay, roles, places and other. The company is the
  first field without YC/Series notes.
- One job per role: a header that lists 3+ roles (or `A + B`, `A & B`) is
  split; a header saying "Multiple roles" or naming no role takes the short
  role lines from the body (requirement lines such as "5+ years" are not
  roles). Multi-role ids are `hn-<post>-<role slug>`.
- `job_url` is the first non-HN link in the post, else the HN permalink;
  both go in `apply_links`.
- December 2026 thread: 208 posts became 317 jobs; 12 passed `_default` on
  the first live dry run across two threads (618 posts).

## Access

- HN API docs (<https://github.com/HackerNews/API>): "There is currently no
  rate limit." Documented endpoints `/v0/item/<id>.json`, `/v0/maxitem`,
  `/v0/jobstories`, `/v0/updates`. MIT-licensed repo.
- Algolia HN Search API (<https://hn.algolia.com/api>): public, no key, the
  documented search API for HN. (Its doc page is JS-rendered; the commonly
  cited limit of 10,000 requests/hour per IP could not be re-read today:
  verify before relying on it. We need ~2 requests per run.)
- `news.ycombinator.com/robots.txt`: `User-Agent: *`, `Crawl-delay: 30`,
  disallows only action URLs (`/login`, `/vote?`, `/reply?`, `/x?` and
  similar). Irrelevant when we use the APIs.
- YC Terms of Use (<https://www.ycombinator.com/legal/>): "In connection
  with your use of the Site you will not engage in or use any data mining,
  robots, scraping"; and no access "through any means not intentionally
  made available or provided for through the Site". The APIs are the means
  HN made available, so we use them and never scrape `news.ycombinator.com`
  HTML.
- Blocking: none. Several requests failed with a TLS reset at connect time
  (`SSL_ERROR_SYSCALL`) and worked on a retry; this looked like local
  network flakiness (other hosts did it too), not blocking. The shared
  HTTP retry covers it.
- Login: none.

## How it would be fetched

1. **Find the thread** (1 request):
   `GET https://hn.algolia.com/api/v1/search_by_date?tags=story,author_whoishiring&hitsPerPage=4`
   → keep hits whose `title` starts `Ask HN: Who is hiring?`; newest first.
   Same call discovery already makes. Dec 2026 = `50716606`
   (created 2026-12-01T16:01Z).
2. **Read all posts** (1 request, ~400 KB):
   `GET https://hn.algolia.com/api/v1/items/{thread_id}` → `children` =
   top-level posts (208 on 2026-12-10, deleted posts already left out),
   each with `id`, `author`, `created_at`, `created_at_i`, `text` (HTML),
   `children` (replies, ignored).
   Alternative: `search_by_date?tags=comment,story_{id}&hitsPerPage=1000`
   returns all 333 comments flat; filter `parent_id == thread_id`.
   Fallback: Firebase `/v0/item/{thread_id}.json` → `kids` (266 ids,
   including deleted/dead) then one request per kid; too many calls to be
   the default.
3. **Parse each post** (unescape HTML first: HN writes `/` as `&#x2F;`):
   - Header = text before the first `<p>`. 180/208 (87 %) have ≥2 `|`.
     Split on `|`; field 1 = `company` (strip `(YC W24)`, `(Series B)`).
   - `title`: the first field matching a role pattern (engineer,
     developer, SRE, ...). If the header names several roles or says
     "Multiple roles" (23 posts name more than one), emit one row with
     the header's role text; do not try to split into roles.
   - `location` / `work_mode`: fields matching `REMOTE`, `ONSITE`,
     `HYBRID`, and place names. 111 headers say remote; 17 of those also
     say hybrid/onsite (mode `hybrid`).
   - US-remote: `REMOTE (US…)`/`North America`/`Americas` (38), worldwide
     / anywhere (9), bare `REMOTE` with no region (5, treat as unknown and
     let the criteria decide). Non-US-only phrases (`EU only`, `Canada`)
     → not US.
   - `job_url`: first `href` in the post that is not `news.ycombinator.com`
     and not `mailto:`; else the HN permalink
     `https://news.ycombinator.com/item?id={id}`. Always put the permalink
     in `apply_links`. 176/208 posts have a link.
   - `posted_at`: the comment's `created_at` (UTC). Edits do not change
     it; Algolia's `updated_at` changes on re-indexing (153/333 differ), so
     it is not an edit date.
   - Description: the whole post text (for flags and `desc_sig`).
   - `result.saw(item, "created_at")` for every post.
4. **Window and interval:** one thread per month; posts arrive mostly on
   days 1–3 (153/208) with a tail through the month. Read the current
   thread every 12 h; in the first 2 days of a month also read the previous
   thread once more. `complete=True` (each read is the whole thread).

## How much of it we'd want

December 2026: 208 posts, ~184 mention software roles, 111 remote in the
header, ~52 remote + software + US-or-anywhere by a rough regex. So about
**40–55 relevant posts a month**, before title/seniority criteria. Small
in count, but largely jobs no other source has.

## Risks and solutions

| Risk | Solution |
|---|---|
| Free text: no fixed field order | Classify fields by pattern, not position; fall back to "company = first field, title = header"; send unparsed posts through anyway with title = header text so nothing is silently lost |
| One post, many roles | One row per post (`hn-{id}`); title is the role text. Accept that criteria checks on a multi-role title are coarse |
| Duplicates with company boards | If the post links to a Greenhouse/Lever/Ashby board already in the companies list, skip the post (the board adapter has the real jobs). Otherwise the merger's same-company + title match (merger.md) catches the rest; most posts have no other source |
| Thread lookup picks "Who wants to be hired?" | Match the title prefix exactly (as `from_hn` does) |
| Deleted or flagged posts | Algolia `items` already omits them; Firebase marks `deleted`/`dead` |
| Old posts filling rows | Posted date is the comment date; the normal age filter drops posts older than its window |

## Plan

- Adapter type: JSON API (same `Http.get_json` as discovery). Share the
  thread lookup with `discovery.from_hn` (one helper both call).
- Effort: **M** (the free-text parser and its tests are the work; fetching
  is trivial).
- Done when: a run reads the current thread in ≤ 3 requests; every post
  becomes a `Job` with `hn-{id}`, company, title, mode, `posted_at`,
  `job_url`; posts linking to known ATS boards are skipped; a test fixture
  from the December 2026 thread parses ≥ 85 % of headers into company +
  title + mode.

## Related

- HN "jobs" (YC-company ads, `news.ycombinator.com/jobs`, API
  `/v0/jobstories`) is a separate registry row; not covered here.
- [hnhiring.md](hnhiring.md): HNHIRING mirrors these threads and is behind a
  challenge; the official APIs give the same posts.

## References

| Link | What | Checked |
|---|---|---|
| <https://github.com/HackerNews/API> | Firebase API docs, "no rate limit" | 2026-12-10 |
| <https://hn.algolia.com/api> | Algolia HN Search API docs | 2026-12-10 |
| `https://hn.algolia.com/api/v1/search_by_date?tags=story,author_whoishiring&hitsPerPage=12` | thread list, 200 | 2026-12-10 |
| `https://hn.algolia.com/api/v1/items/50716606` | Dec 2026 thread, 208 posts, 200 | 2026-12-10 |
| `https://hacker-news.firebaseio.com/v0/item/50716606.json` | 266 kids, 200 | 2026-12-10 |
| <https://news.ycombinator.com/robots.txt> | robots, crawl-delay 30 | 2026-12-10 |
| <https://www.ycombinator.com/legal/> | YC terms (no scraping of the Site) | 2026-12-10 |
| `src/scrapers/discovery.py` `from_hn` | existing HN read for discovery | 2026-12-10 |
