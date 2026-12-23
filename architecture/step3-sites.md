# Step 3: more job sites

Every site from the Step 3 list was checked on 2026-12-10. Sites with something reusable have their own
page in [sites/](sites/) with method, risks and plan. This
page is the summary and the build record.

## Verdicts

- **GO**: readable; built.
- **NOT BUILT**: readable, no adapter.
- **NO**: not readable with plain requests, not built. Pages exist only for
  sites with something reusable (a feed, sitemap or API).

| Site | Verdict | How | Status | Page |
|---|---|---|---|---|
| Hacker News "Who is hiring?" | GO | official Algolia API, one job per role | **live**, 12 h | [hn.md](sites/hn.md) |
| Jobgether | GO | documented public jobs API (POST) | **live**, 6 h | [jobgether.md](sites/jobgether.md) |
| That Startup Job | GO | server-rendered list pages | **live as company discovery** (weekly); its jobs are ATS copies | [thatstartupjob.md](sites/thatstartupjob.md) |
| Himalayas, Built In, Remotive, Working Nomads, Remote Rocketship | GO | built in Steps 1–2 | live | see [sources.md](sources.md) |
| Simplify | GO | page JSON on one curated list (30 jobs, no paging) | **live**, every 3 h; `job_url` is Simplify's page | [simplify.md](sites/simplify.md) |
| Jobright | GO | page data on `/remote-jobs` | **live**, hourly; apply link needs login, so `job_url` is Jobright's page | [jobright.md](sites/jobright.md) |
| VentureFizz | GO, **blocked** | WordPress API | built, row off: the site's firewall blocked us during research on 2026-12-10 | [venturefizz.md](sites/venturefizz.md) |
| YC jobs (ycombinator.com/jobs) | NOT BUILT | page JSON | YC companies already come in via discovery | [ycjobs.md](sites/ycjobs.md) |
| Work at a Startup (YC) | NO | — | refuses our reader (406); login to apply | [ycjobs.md](sites/ycjobs.md) |
| Welcome to the Jungle (Otta) | NO | — | list needs JS; job pages 403 | [welcometothejungle.md](sites/welcometothejungle.md) |
| VentureLoop | NO | — | account and paid plan needed | [ventureloop.md](sites/ventureloop.md) |
| We Are Distributed | NO | — | feed 403 | [wearedistributed.md](sites/wearedistributed.md) |
| Adzuna | off | API built; trial is 25 calls total | disabled | [adzuna.md](sites/adzuna.md) |
| Kellogg startup job-board guide | not a job source | list of 32 boards; 10 already covered, the rest mostly VC boards | — | [kellogg-boards.md](sites/kellogg-boards.md) |

## What was built

- `sources/hn.py`: reads this and last month's threads. Posts are split into
  one job per role; roles come from the body when the header says "multiple
  roles". Discovery now uses the same thread helpers.
- `sources/jobgether.py`: one search per title phrase, US + full remote,
  newest first, 2 pages of 25. `Http.post_json` was added for it.
- `discovery.py` `from_tsj`: That Startup Job's US-remote list (5 pages a
  week); companies with a matching title become board guesses, the same way
  YC companies are tried.

- `sources/jobright.py`: the `/remote-jobs` page data, hourly.

First live dry runs: HN 618 posts → 12 matching jobs; Jobgether 379 jobs →
104 matching; Jobright 20 jobs → 9 matching.

## Open

- **Unidentified tabs** from the Step 3 screenshots: the "Senior Software
  Engineer I (L4) – Student Engagement" job page, "Startup Jobs in United
  States", "Remote Jobs | Work from Home jobs", and two unnamed "New Tab"s.
  Their URLs are needed to check them.
- **Kellogg candidates** (NEA, Lerer Hippeau, LLR, Torch, Next Play) run
  on Getro or Consider. Their internal APIs are not used,
  so they stay out unless a public feed turns up.
