# ycjobs (YC Work at a Startup + ycombinator.com/jobs)

| | |
|---|---|
| Status | researched 2026-12-10 — verdict: **OWNER** for `ycombinator.com/jobs` (terms forbid scraping); **NO** for `workatastartup.com` (refuses our user agent, login to apply). Recommendation: **don't build**; YC companies already come in through discovery |
| Method | plain HTTP; Inertia app, jobs in the page's `data-page` JSON |
| `job_id` | `yc-` + the site's numeric job id, if ever built |
| Company list needed | no |

## What the site is

Jobs at Y Combinator companies. Two front doors, one database:

- **`workatastartup.com` (WaaS)**: the full board, with search and apply.
  Our plain request got **HTTP 406 with an empty body** (a Rails app behind
  Cloudflare; 406 is what Rails' browser-version check returns to
  non-browser user agents). Applying needs a YC account (every apply link goes
  to `account.ycombinator.com/authenticate`).
- **`ycombinator.com/jobs`**: the public face. Server-rendered landing pages
  per role and location, e.g. `/jobs/role/software-engineer/remote`.

Volume and value:

- `/jobs/role/software-engineer/remote` returned **26 jobs**.
  `?page=2` returned the **same 26 jobs in a different order**: the page is a
  sample, not a pageable list. The site says it has "thousands" of jobs.
- Of the 26, about 15 were remote US software roles.
- No company ATS link: the apply button needs a YC login.
- Posted date is relative only (`createdAt`: "2 months", "almost 4 years").
- **Unique value: low.** YC companies already feed `_companies` through the
  yc-oss list (source D in [company-discovery.md](../company-discovery.md)),
  and their Ashby/Greenhouse/Lever boards are read directly. These pages add
  at most a few companies whose board name we could not guess.

## Access

- `ycombinator.com/robots.txt`: `Allow: /`; disallows only `/verify/*`,
  `/library?*` and `/companies?*`. `/jobs/...` and
  `/companies/{slug}/jobs/...` are allowed.
- `workatastartup.com/robots.txt`: `Disallow:` (empty, all allowed), but the
  site answers 406 to our user agent.
- Terms (<https://www.ycombinator.com/legal>, Terms of Use, "Site Content,
  Software and Trademarks"): "you will not engage in or use any data mining,
  robots, scraping or similar data gathering or extraction methods." and "you
  agree not to implement any measures to circumvent such blocking". No
  separate WaaS terms are linked.
- Bot protection: WaaS refuses our user agent (406). On
  `ycombinator.com` several requests failed with TLS resets
  (`SSL_ERROR_SYSCALL`); the same error hit other, unrelated sites from this
  machine during the session, so it is not evidence of blocking.
- Login: needed for WaaS search and every apply link.

## How it would be fetched (ycombinator.com only, if the owner wants it)

- `GET https://www.ycombinator.com/jobs/role/software-engineer/remote`.
  Other role slugs: `software-engineer, designer, product-manager, ...`;
  location slugs `san-francisco, new-york, los-angeles, seattle, austin,
  chicago, india`, plus `remote`.
- Parse `<div id="app" data-page="...">` (HTML-escaped JSON) →
  `props.jobPostings[]`.
- Fields: `id, title, url (/companies/{slug}/jobs/{key}-{slug}), location
  ("San Francisco, CA, US / Remote (US)"), type, role, roleSpecificType,
  salaryRange, equityRange, minExperience, visa ("US citizen/visa only", "Will
  sponsor"), companyName, companyUrl, companyBatchName, companyOneLiner,
  createdAt (relative), lastActive (relative)`.
- No paging. Window unknown (sample). Suggested interval: 24 h.
- Job pages (`/companies/{slug}/jobs/...`) were not read (TLS errors); they
  may carry JSON-LD.

## Risks and solutions

| Risk | Solution |
|---|---|
| Terms forbid scraping | Owner decision (D32/D34 pattern); without it, skip |
| Only a sample of ~26 jobs per page, no paging | Accept small yield, or skip |
| No company apply link; apply needs login | `job_url` would be the YC page; little use for AiRG |
| Relative dates only | Compute `posted_at` approximately, or treat as unknown |
| WaaS 406 to non-browsers | No workaround (D36) |

## Plan

- Adapter type: **none** (recommended). If the owner wants it: page-json
  (Inertia), effort **S**.
- Done when (if built): one run reads the remote SWE page, yields jobs with
  `yc-{id}`, and flags `visa` text in the notes.

## References

| Link | What | Checked |
|---|---|---|
| <https://www.ycombinator.com/robots.txt> | allows `/jobs` | 2026-12-10 |
| <https://www.workatastartup.com/robots.txt> | allows all | 2026-12-10 |
| <https://www.workatastartup.com/> | 406 to our user agent | 2026-12-10 |
| <https://www.ycombinator.com/legal> | Terms of Use: no scraping | 2026-12-10 |
| <https://www.ycombinator.com/jobs/role/software-engineer/remote> | 26 jobs, `?page=2` same set | 2026-12-10 |
