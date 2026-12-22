# jobgether (Jobgether)

| | |
|---|---|
| Status | **blocked**: the API answers HTTP 403 to every request since at least 2026-12-15, from GitHub and from a home connection. Row turned off 2026-12-21 (D36). Before: **live** since 2026-12-10, every 6 h, 2 pages per title phrase (`source.max_pages`) |
| Method | documented public JSON API, no key: `POST https://jobgether.com/api/v1/jobs` |
| `job_id` | `jg-` + the API's `id` |
| Company list needed | no |

## What the site is

A Belgian remote-first job aggregator: it "aggregates flexible and remote
job openings from around the world" (its client terms). Many listings come
from company career pages and ATS boards (Greenhouse, Lever, Ashby), which we
already read directly, so the overlap will be large. Its value is reach into
companies we don't list on our company boards. US-remote SWE volume was not
measured: the website answered our probe with 403 (below).

## Access

- **API docs:** <https://jobgether.com/developers> and
  <https://jobgether.com/astroapi/ai/jobs/docs>. "Public, unauthenticated GET
  endpoint to search current job listings" (`llms.txt`); "it is public and
  unauthenticated, needs no API key or signup". "We rate-limit at the edge
  rather than issuing keys, so keep request volume reasonable and cache what
  you can." For high volume they ask you to email support@jobgether.com first.
- **robots.txt** (`User-agent: *`): `Allow: /`, `Allow: /astroapi/ai/jobs.json`,
  `Allow: /astroapi/ai/jobs.json?*`, but `Disallow: /*?*`. So a GET to
  `/api/v1/jobs?…` with a query string is disallowed for crawlers; the
  documented `POST /api/v1/jobs` with a JSON body has no query string. The
  allowed `/astroapi/ai/jobs.json` path is the old one, which the docs say
  "stops responding on 2026-09-28" (robots.txt not yet updated).
  Also `Content-Signal: search=yes, ai-input=yes, ai-train=no`.
- **Terms of Use** (<https://jobgether.com/terms-of-use>, updated
  2026-09-07), §4.5: "refrain from accessing the Platform or extracting its
  content by automated means (bots, scrapers, crawlers)"; §9: "All acts of
  extraction, data mining, scraping and similar acts with respect to the
  elements (or certain elements) of the Platform are strictly prohibited."
  The published API is Jobgether's own offer of automated access, so this
  page treats the API as allowed and the website pages as not. Flag for the
  owner if that reading is in doubt.
- **Bot protection seen:** Cloudflare in front. `robots.txt` → 200.
  `GET /search-offers?…` (a query URL that robots disallows; our mistake) →
  **403** `Forbidden` (9-byte body, no challenge page). Per the probing rules,
  probing stopped there; the API itself was **not** called.
- **Login:** none for the API.

**Checked 2026-12-10:** `POST /api/v1/jobs` with our user agent answers 200
JSON. The US location slug is `united-states` (the 400 for an unknown slug
only points at the docs). First live dry run: 379 fetched, 104 passed
`_default`. The adapter uses `Http.post_json`, so no URL has a query string.

## How it would be fetched

Verified by a call on 2026-12-10:

```
POST https://jobgether.com/api/v1/jobs
{"keyword": "software engineer", "locations": ["<US slug>"],
 "remoteType": "full-remote", "sort": "date", "limit": 25, "page": 1}
```

- Parameters: `keyword`, `jobReferences` (job-function slugs such as
  `frontend-developer`), `locations` (country/continent/city slugs; the US
  slug must be read from a 400 response, which lists allowed values),
  `remoteType` (`full-remote`, `remote-first`, `hybrid`), `includeHybrid`,
  `industries`, `contractType`, `experience`, `salaryMin/Max`, `currency`,
  `sort` (`relevance` default, or `date`).
- Paging: `page` 1–10, `limit` ≤ 25 → at most 250 jobs per query;
  `pagination.hasMore` says whether to continue. No date filter.
- Fields: `id, title, company, url, location, remote, contractType,
  experience, salaryRange, jobFunctions, postedAt`.
- Apply link: none. "Each job's `url` is its Jobgether listing page, not an
  external apply link." `job_url` = the Jobgether page; the merger adds the
  company's link when another site has the same job.
- Posted date: `postedAt`. Remote/US: `remote` + `location`.
- Window: newest first with `sort=date`; 2–3 pages should cover a day.
- Interval: every 6 h, 2–3 calls a run.

## Risks and solutions

| Risk | Handling |
|---|---|
| Edge blocks our user agent (403 seen on the website) | One check before building; if blocked, NO (D36) |
| Old `/astroapi/` path already retired; API may move again | Missing fields → `changed` status and a failed workflow (email) |
| Terms forbid automated extraction of the website | Use only the documented API; never read website pages |
| Heavy overlap with Greenhouse/Lever/Ashby | Merger dedupes by company + title; keep Jobgether rows only as extra coverage |
| No company apply link | `job_url` = Jobgether page; merger fills the company link from other sites |
| Edge rate limit | 2–3 calls per run, shared HTTP backoff on 429 |

## Plan

- Adapter: **API** (JSON, POST). Effort: **S**.
- Done when: the 403 check passes; one run returns US-remote SWE jobs with
  `postedAt`; `used_fields` cover `id, title, company, url, location,
  remote, postedAt`; a second run inside 6 h adds only new ids.

## References

| Link | What | Checked |
|---|---|---|
| <https://jobgether.com/developers> | API docs (`/api/v1/jobs`, params, limits) | 2026-12-10 |
| <https://jobgether.com/llms.txt> | "public and unauthenticated" API statement | 2026-12-10 |
| <https://jobgether.com/robots.txt> | `Disallow: /*?*`, allows old `jobs.json` | 2026-12-10 |
| <https://jobgether.com/terms-of-use> | §4.5 and §9 forbid scraping (updated 2026-09-07) | 2026-12-10 |
| <https://jobgether.com/terms-of-service> | client terms; nothing on scraping (2024-10-11) | 2026-12-10 |
