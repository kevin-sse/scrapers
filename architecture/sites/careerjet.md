# careerjet (Careerjet)

| | |
|---|---|
| Status | researched 2026-12-10 — verdict: **KEY** (partner API needs a publisher key the owner must request; the website serves a bot challenge) |
| Method | Careerjet partner search API (JSON), with a key |
| `job_id` | `cj-` + the job's id/url hash, once the response is seen |
| Company list needed | no |

## What the site is

A worldwide job search engine that aggregates ads from boards and company
sites, with a partner (publisher) API meant for sites that display its
jobs and send clicks back.

**Unique value vs our sources:** low to medium. Like Adzuna it is an
aggregator: broad US coverage, but most jobs also reach us via ATS boards
or LinkedIn/Indeed (TheirStack). Its value is the long tail of company
career pages.

## Access

- **robots.txt** (`www.careerjet.com`, `User-agent: *`): disallows
  `/search/query.html`, `/search/rss.html`, `/job/`, `/jobview/`,
  `/clk/`, `/apply/`, `/partners/remote.html` and query params such as
  `?p=`, `?sort=`, `?radius=`. The website search and RSS are disallowed.
- **Website:** `GET https://www.careerjet.com/` answered **200 with a
  Cloudflare Turnstile check page** (`cf-turnstile`), not the site. Per our
  rules, probing of `www.careerjet.com` stopped there; terms and the API
  docs page (<https://www.careerjet.com/partners/api>) were not read.
- **API (from search results, not read on the site):** older clients
  send an `affid` partner id (plus `user_ip`, `user_agent`) to
  `public.api.careerjet.net/search`; a newer v4 endpoint
  `search.api.careerjet.net/v4/query` reportedly takes the key as the
  basic-auth user name. Both need a publisher account. Nothing was
  requested from either API host.
- **Login:** a free publisher account to get the key (owner to request).

## How it would be fetched (to confirm against the docs once the key exists)

```
GET https://search.api.careerjet.net/v4/query?locale_code=en_US&keywords=software+engineer&location=remote&sort=date&page=1&pagesize=…
```

- Expected fields (client libraries): `title, company, locations, date,
  salary, url, description, site`.
- Remote/US: `locale_code=en_US` plus "remote" in keywords or location;
  the run loop's filter does the rest.
- Volume, window, interval: unknown until a keyed call. Likely like Adzuna:
  2 pages per phrase every 12 h.

## Risks and solutions

| Risk | Handling |
|---|---|
| Key needed | Owner requests a publisher key; store in GitHub secrets like Adzuna |
| Partner terms may require showing jobs to users / sending real user IP | Read the partner terms with the key; skip if they require a public site |
| Overlap with Adzuna/TheirStack | Merger dedupes |

## References

| Link | What | Checked |
|---|---|---|
| <https://www.careerjet.com/robots.txt> | search and RSS disallowed | 2026-12-10 |
| <https://www.careerjet.com/> | Turnstile challenge page; host not probed further | 2026-12-10 |
| <https://www.careerjet.com/partners/api> | API docs (not read: host challenged) | — |
| <https://github.com/careerjet/careerjet-api-client-python> | official client (affid, user_ip) — from search results | 2026-12-10 |
