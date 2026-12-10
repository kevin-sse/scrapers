# idealist (Idealist)

| | |
|---|---|
| Status | researched 2026-12-10 — verdict: **NO** (jobs load in the browser from a hosted search index that needs a key from the site's code; terms forbid automated access; nonprofit jobs, few software roles) |
| Method | none |
| Company list needed | — |

## What the site is

A nonprofit and social-impact job and volunteer board (US-based, "200,000
organizations"). It has a remote filter (`locationType=REMOTE`), but
software engineering roles are rare.

## Access

- **robots.txt:** `*` allowed except `*/third-party-login?provider=*`;
  `Google-Extended` is disallowed from `/en/careers/`.
- **Terms** (<https://www.idealist.org/en/terms-of-service>, last updated
  2026-06-15): users shall not "(j) access or use the Services by means of
  any automated program, expert system, electronic agent or "bot", manual
  or automated software, devices or other processes (including but not
  limited to spiders, robots, scrapers, crawlers, avatars, data mining
  tools, or the like) … (k) scrape, copy, republish, license or sell the
  data or information on the Services".
- **Bot protection seen:** none (3 requests, all 200).
- **Login:** not needed to browse.
- **API:** the "Open Network API" page
  (<https://www.idealist.org/en/open-network-api>) is a paid, inquiry-based
  partner API for volunteer opportunities (VolunteerMatch), not jobs.

## How it would be fetched (findings)

- `GET https://www.idealist.org/en/jobs?locationType=REMOTE&q=software%20engineer`
  → 200, React Router page with no job data in the HTML (no JSON-LD, no page
  JSON); results come from a hosted search index whose key is in the site's
  code. Not called, not to be used.

## References

| Link | What | Checked |
|---|---|---|
| <https://www.idealist.org/robots.txt> | broadly allowed | 2026-12-10 |
| <https://www.idealist.org/en/terms-of-service> | (j), (k): no bots, no scraping | 2026-12-10 |
| <https://www.idealist.org/en/open-network-api> | paid volunteer API only | 2026-12-10 |
