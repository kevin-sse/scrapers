# whoshiringdevs (Who's Hiring Devs)

| | |
|---|---|
| Status | **live** since 2026-12-24, every 6 h (`sources/whoshiringdevs.py`) |
| Method | RSS: `https://whoshiringdevs.com/feed.xml` (50 newest jobs, about 20 hours) |
| `job_id` | `whd-` + the number at the end of the job's address |
| Company list needed | no |

## What the site is

Developer jobs that founders, team leads and engineers posted themselves on X,
LinkedIn, Bluesky, Hacker News, Reddit and Mastodon.

**Unique value:** good for its size. On 2026-12-24, 3 of 50 jobs matched our
criteria and none was in the Jobs sheet.

## Access

- **Terms:** none found (`/terms`, `/tos` and `/legal` answer 404). The site
  links the feed in its page head. `robots.txt` closes `/api/`, which we don't use.

## How it is fetched

One request. The place is only in the one-line description:

- "– remote · us." is a remote job for the US.
- "– Seattle, United States." has no mark, so it is read as an office job. The
  site marks its remote jobs.
- No place at all is unknown; the row sets `accept_unknown_country: false`.

## Limits of the data

- No salary, description or employer link; the job page links to the original post.

## References

| Link | What | Checked |
|---|---|---|
| <https://whoshiringdevs.com/feed.xml> | feed | 2026-12-24 |
| <https://whoshiringdevs.com/robots.txt> | crawl rules | 2026-12-24 |
