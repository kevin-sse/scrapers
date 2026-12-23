# consider (Consider-hosted VC portfolio job boards)

| | |
|---|---|
| Status | researched 2026-12-10 — **NO**: job lists are not in the page HTML; they load only through Consider's CSRF-protected search API. |
| Method | none |
| Boards | Sequoia, Lightspeed, Bessemer, Kleiner Perkins, First Round, NEA |

## What the site is

Consider is a SaaS that runs portfolio job boards for VC firms. Each board
is a single-page app: the server sends a ~20 KB shell, and the browser then
asks Consider's search API for jobs.

## Per-board results

| Board | Host | What `/jobs` returned | Verdict |
|---|---|---|---|
| Sequoia | jobs.sequoiacap.com | 200, 20 KB shell, no jobs | NO |
| Lightspeed | jobs.lsvp.com | 200, 21 KB shell, no jobs | NO |
| Bessemer | jobs.bvp.com | 200, 22 KB shell, no jobs | NO |
| Kleiner Perkins | jobs.kleinerperkins.com | 200, 20 KB shell, no jobs | NO |
| First Round | jobs.firstround.com | redirected to `/talent-network/login` (login) | NO |
| NEA | careers.nea.com | **403 Cloudflare challenge** ("Just a moment…"); stopped | NO |

NEA's platform is inferred from its robots.txt, which is byte-identical to
the other Consider boards; the page itself could not be read.

The earlier note in `merger/architecture/job-sites.md` ("the first page of
jobs is in the page itself") did not hold on 2026-12-10: the only embedded
JSON (`window.serverInitialData`) holds board config, a `csrfToken`, and
talent-network form fields, but no jobs. A filtered URL
(`/jobs?jobTypes=Software+Engineer&locations=United+States&remoteOnly=true`)
returned the same shell. `/sitemap.xml` → 404.

## Access

- **Login:** First Round requires one.

## How it would be fetched

No jobs in HTML, no sitemap, no feed. The
search API needs the page's CSRF token.

## Risks and solutions

| Risk | Handling |
|---|---|
| Jobs only via CSRF-protected API | Skip; ask a board operator for a feed if these portfolios matter |

## Plan

- No adapter. Most Consider portfolio companies use Greenhouse, Lever or
  Ashby, which we read directly; company discovery from the boards'
  `/companies` pages could be checked separately.

## References

| Link | What | Checked |
|---|---|---|
| <https://jobs.sequoiacap.com/jobs> | shell only; `serverInitialData` has no jobs | 2026-12-10 |
| <https://jobs.sequoiacap.com/sitemap.xml> | 404 | 2026-12-10 |
| <https://jobs.firstround.com/jobs> | redirects to login | 2026-12-10 |
| <https://careers.nea.com/> | 403 Cloudflare challenge | 2026-12-10 |
