# Step 3: more job sites

Every site from the Step 3 list was checked on 2026-12-10. Each has its own
page in [sites/](sites/) with access checks, method, risks and plan. This
page is the summary and the build record.

## Verdicts

- **GO**: allowed and readable; built.
- **OWNER**: readable, but the site's terms forbid automated reading (or
  can't be found). Only the owner can decide; nothing is built until then.
- **NO**: a bot check, login or paywall blocks reading. Under D36 we don't
  get around blocks, so these are not built.

| Site | Verdict | How | Status | Page |
|---|---|---|---|---|
| Hacker News "Who is hiring?" | GO | official Algolia API, one job per role | **live**, 12 h | [hn.md](sites/hn.md) |
| Jobgether | GO | documented public jobs API (POST) | **live**, 6 h | [jobgether.md](sites/jobgether.md) |
| That Startup Job | GO | server-rendered list pages | **live as company discovery** (weekly); its jobs are ATS copies | [thatstartupjob.md](sites/thatstartupjob.md) |
| Himalayas, Built In, Remotive, Working Nomads, Remote Rocketship | GO | built in Steps 1–2 | live | see [sources.md](sources.md) |
| Simplify | OWNER → approved (D42) | page JSON on one curated list (30 jobs, no paging) | **live**, every 3 h; `job_url` is Simplify's page | [simplify.md](sites/simplify.md) |
| Jobright | OWNER → approved (D41) | page data on `/remote-jobs` | **live**, hourly; apply link needs login, so `job_url` is Jobright's page | [jobright.md](sites/jobright.md) |
| VentureFizz | OWNER → approved (D42), **blocked** | WordPress API | built, row off: the site's firewall blocked us during research on 2026-12-10 | [venturefizz.md](sites/venturefizz.md) |
| YC jobs (ycombinator.com/jobs) | OWNER, not recommended | page JSON | terms forbid scraping; YC companies already come in via discovery | [ycjobs.md](sites/ycjobs.md) |
| Work at a Startup (YC) | NO | — | refuses our reader (406); login to apply | [ycjobs.md](sites/ycjobs.md) |
| Indeed | NO | — | Cloudflare "Security Check" (403) | [indeed.md](sites/indeed.md) |
| Hiring Cafe | NO | — | Cloudflare challenge | [hiringcafe.md](sites/hiringcafe.md) |
| TrueUp | NO | — | Cloudflare challenge; job pages members-only | [trueup.md](sites/trueup.md) |
| Zippia | NO | — | Cloudflare Turnstile | [zippia.md](sites/zippia.md) |
| Welcome to the Jungle (Otta) | NO | — | search disallowed, CDN 403, terms forbid | [welcometothejungle.md](sites/welcometothejungle.md) |
| startup.jobs | NO | — | Cloudflare challenge | [startupjobs.md](sites/startupjobs.md) |
| VentureLoop | NO | — | account and paid plan needed | [ventureloop.md](sites/ventureloop.md) |
| We Are Distributed | NO | — | feed 403; terms forbid | [wearedistributed.md](sites/wearedistributed.md) |
| Ruby On Remote | NO | — | Cloudflare | [rubyonremote.md](sites/rubyonremote.md) |
| Climatebase | NO | — | Cloudflare | [climatebase.md](sites/climatebase.md) |
| HNHIRING | NO | — | bot shield; only mirrors HN, which we read directly | [hnhiring.md](sites/hnhiring.md) |
| Adzuna | off (D40) | API built; site blocks readers; trial is 25 calls total | disabled | [adzuna.md](sites/adzuna.md) |
| Kellogg startup job-board guide | not a job source | list of 32 boards; 10 already covered, the rest mostly VC boards | — | [kellogg-boards.md](sites/kellogg-boards.md) |

## What was built

- `sources/hn.py`: reads this and last month's threads. Posts are split into
  one job per role; roles come from the body when the header says "multiple
  roles". Discovery now uses the same thread helpers.
- `sources/jobgether.py`: one search per title phrase, US + full remote,
  newest first, 2 pages of 25. `Http.post_json` was added because the site's
  robots.txt disallows query-string URLs.
- `discovery.py` `from_tsj`: That Startup Job's US-remote list (5 pages a
  week); companies with a matching title become board guesses, the same way
  YC companies are tried.

- `sources/jobright.py`: the `/remote-jobs` page data, hourly (D41).

First live dry runs: HN 618 posts → 12 matching jobs; Jobgether 379 jobs →
104 matching; Jobright 20 jobs → 9 matching.

## Open

- **OWNER decisions:** YC jobs (Jobright approved as D41; Simplify and VentureFizz as D42). Each page
  states what the terms say. A yes needs the owner to accept that risk, as
  with D32.
- **Unidentified tabs** from the Step 3 screenshots: the "Senior Software
  Engineer I (L4) – Student Engagement" job page, "Startup Jobs in United
  States", "Remote Jobs | Work from Home jobs", and two unnamed "New Tab"s.
  Their URLs are needed to check them.
- **Kellogg candidates** (NEA, Lerer Hippeau, LLR, Torch, Next Play) run
  on Getro or Consider. Their internal APIs are not used (earlier decision),
  so they stay out unless a public feed turns up.
