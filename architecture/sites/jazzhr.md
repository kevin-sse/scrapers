# jazzhr (JazzHR, applytojob.com)

| | |
|---|---|
| Status | **live** since 2026-12-24, every 24 h (`sources/jazzhr.py`) |
| Method | HTML: `https://<company>.applytojob.com/apply`, then the JobPosting data on matching job pages |
| `job_id` | `jz-` + the job's code in lowercase |
| Company list needed | yes (`_companies`; discovery finds them from links in the Jobs sheet) |

## Access

- **Terms** (<https://www.jazzhr.com/terms-of-service/>) are for customers who
  buy JazzHR and say nothing about reading public career pages.
- **`robots.txt`** on a company's site closes only `/cb` for ordinary readers.
- No public job API was found.

## How it is fetched

1. The board page lists every job with its title and place, but no date.
2. Only jobs whose title has one of our search phrases are opened, for the
   date, country, salary and description. At most 60 a run, remote jobs first within each board.
3. A matching job whose page couldn't be read is left for the next run. Without
   a date an old job would look new.

- Remote jobs say "Remote" as their place. A bare city is read as an office job.
- `company_url` = `hiringOrganization.sameAs` in the job page's data.
- An unknown company name leads to jazzhr.com with status 200. The page's
  canonical address tells the two apart; the plain link is on every board.
- Pages take about 3 seconds, so a run over 20 companies takes 1 to 2 minutes.
  The row sets `max_boards` to 60 to keep runs short.

**Options** (`criteria.source`): `boards`, `max_boards`, `queries`, `max_pages`.

## References

| Link | What | Checked |
|---|---|---|
| <https://www.jazzhr.com/terms-of-service/> | customer terms | 2026-12-24 |
| <https://ascendingdc.applytojob.com/robots.txt> | crawl rules | 2026-12-24 |
