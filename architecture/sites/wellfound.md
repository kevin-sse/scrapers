# wellfound (Wellfound, formerly AngelList Talent)

| | |
|---|---|
| Status | researched 2026-12-10 — verdict: **OWNER** (public role pages reachable; terms forbid scraping) |
| Method | plain HTTP; role landing page embeds jobs as JSON (`__NEXT_DATA__` → `props.pageProps.apolloState.data`) |
| `job_id` | `wf-` + the `JobListingSearchResult` id |
| Company list needed | no |

## What the site is

The largest startup job board. Many small startups post only here (jobs
are applied to on Wellfound, not on an ATS). The remote software-engineer
landing page reported `totalJobCount: 2203` across `totalStartupCount:
1144` startups (20 startups a page, 58 pages).

**Unique value vs our sources:** high. Seed and Series A startups that
have no Greenhouse/Lever/Ashby board, with salary on nearly every job.

## Access

- **robots.txt** (`User-agent: *`): disallows `/_jobs/`, `/search`,
  `/jobs/applications`, `/u/`, `/*?role=*`, `/*?jobId=*` and similar.
  `/jobs` and `/role/r/<role>` pages are allowed.
- **Terms** (<https://wellfound.com/terms>, "last updated on June 5,
  2020"): you will not "copy, disclose or distribute Content except as
  expressly permitted by the Terms (including through the use of automated
  or non-automated harvesting, collection or “scraping”) or otherwise use
  the Site or Services for competitive purposes"; and not "use any
  automated system (including a spider, robot, or offline reader) to access
  the Site or Services in a manner that takes more bandwidth or produces
  greater load on Wellfound's network or servers than a human can
  reasonably produce in the same period of time by using a conventional
  on-line web browser".
- **Bot protection seen:** Cloudflare (pages load the
  `/cdn-cgi/challenge-platform/scripts/jsd/main.js` passive script). No
  challenge was served: 3 requests → 200. Wellfound is known to tighten
  this; treat any 403 as a stop.
- **Login:** not needed to view; needed to apply.

## How it would be fetched

```
GET https://wellfound.com/role/r/software-engineer
```

- This URL served the page `/seoLanding/roleRemoteSearch` (remote jobs for
  the role). Apollo cache key:
  `ROOT_QUERY.talent.seoLandingPageJobSearchResults({"page":1,"remote":true,"role":"software-engineer"})`
  → `startups[]` → `StartupResult` (`name, slug, companySize, highConcept,
  badges`) → `highlightedJobListings[]` → `JobListingSearchResult`.
- Job fields: `id, slug, title, primaryRoleTitle, jobType, remote,
  remoteConfig.kind` (`REMOTE`), `locationNames,
  acceptedRemoteLocationNames` (e.g. `["United States"]`),
  `compensation` ("$100k – $120k"), `liveStartAt` (Unix seconds),
  `yearsExperienceMin/Max, autoPosted, atsSource`.
- `job_url`: likely `https://wellfound.com/jobs/{id}-{slug}` (not
  confirmed; read the card link before building).
- Remote/US: `remote` true and `acceptedRemoteLocationNames` empty or
  containing "United States"; empty lists may mean worldwide.
- Order is by relevance, not date: one page held 40 jobs with
  `liveStartAt` from 2025-07-16 to 2026-12-07. Other roles:
  `/role/r/backend-engineer`, `/role/r/frontend-engineer`,
  `/role/r/full-stack-engineer`, `/role/r/devops-engineer`,
  `/role/r/data-engineer`, `/role/r/machine-learning-engineer`.
- Volume: not measurable from one page (not date-sorted). With 2203 live
  remote SWE jobs, expect roughly 20–50 new a day across roles.
- Window: page 1 only, no date order, so new jobs can be missed. Interval
  if approved: 6 h, one page per role (7 requests a run).

## Risks and solutions

| Risk | Handling |
|---|---|
| Terms forbid scraping and "competitive" use | Owner decision required; public role pages only, low rate, stop on any 403 |
| Cloudflare bot management may start challenging | Stop and mark NO on first 403/challenge |
| Relevance order, page 1 only | Several role pages; `liveStartAt` filters old jobs; accept partial coverage |
| No external apply link | `job_url` = Wellfound page |

## Plan

- Adapter: **page-json** (`__NEXT_DATA__`, Apollo cache). Effort: **S–M**
  (resolve `__ref` links).
- Done when: owner approves; one run per role page yields remote jobs with
  `liveStartAt`, `compensation`, and the startup name.
- Fixture: `tests/fixtures/wellfound.html` — `__NEXT_DATA__` from
  `https://wellfound.com/role/r/software-engineer`, trimmed to 5 job
  listings and their startups.

## References

| Link | What | Checked |
|---|---|---|
| <https://wellfound.com/robots.txt> | `/role/` allowed; `/search`, `/*?role=*` disallowed | 2026-12-10 |
| <https://wellfound.com/terms> | scraping and automated-load clauses (updated 2020-06-05) | 2026-12-10 |
| <https://wellfound.com/role/r/software-engineer> | 2203 remote SWE jobs, 20 startups/page | 2026-12-10 |
