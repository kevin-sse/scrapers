# jooble (Jooble)

| | |
|---|---|
| Status | researched 2026-12-10 — verdict: **KEY** (REST API needs a key the owner must request; the website blocks us with 403) |
| Method | Jooble REST API: `POST https://jooble.org/api/{key}` with a JSON body |
| `job_id` | `jb-` + the API's `id` |
| Company list needed | no |

## What the site is

A worldwide job search aggregator (Ukraine-based) indexing ads from job
boards and company sites, with a free REST API for partners.

**Unique value vs our sources:** low to medium; an aggregator overlapping
Adzuna, LinkedIn and Indeed. Its long tail of small boards is the gain.

## Access

- **robots.txt** (`User-agent: *`): disallows `/away/`, `/desc/`,
  `/redir`, `/SearchResult`, `/employer/api`; `/api/` itself is not
  disallowed.
- **Website:** `GET https://jooble.org/` → **403** with a Cloudflare
  "Just a moment..." challenge. Per our rules, probing stopped; the terms
  and the API page (<https://jooble.org/api/about>) were not read from the
  site.
- **API (from Jooble's help center via search results):** register at
  `jooble.org/api/about` to get a key; then `POST /api/{api_key}` with
  `{"keywords": "...", "location": "...", ...}`. The same Cloudflare edge
  may also block our client; test once after the key arrives.
- **Login:** a free account to get the key (owner to request).

## How it would be fetched (to confirm with the key)

```
POST https://jooble.org/api/<KEY>
{"keywords": "software engineer remote", "location": "United States", "page": 1}
```

- Expected fields (help-center docs): `title, location, snippet, salary,
  source, type, link, company, updated, id`; `totalCount`.
- Volume, window, interval: unknown until a keyed call; plan 2 pages per
  phrase every 12 h.

## Risks and solutions

| Risk | Handling |
|---|---|
| Key needed | Owner requests it; GitHub secret |
| Cloudflare 403 may also hit the API | One test call after the key; if 403, verdict becomes NO |
| `link` goes through Jooble's `/away/` redirect | `job_url` = link; merger fills the company link from other sites |

## References

| Link | What | Checked |
|---|---|---|
| <https://jooble.org/robots.txt> | `/away/`, `/desc/` disallowed | 2026-12-10 |
| <https://jooble.org/> | 403 Cloudflare challenge | 2026-12-10 |
| <https://jooblehelpcenter.freshdesk.com/en/support/solutions/articles/60001448238-rest-api-documentation> | REST API docs (via search results) | 2026-12-10 |
