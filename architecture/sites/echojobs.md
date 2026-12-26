# echojobs (EchoJobs)

| | |
|---|---|
| Status | reader built 2026-12-26 in the browser extension ([`extension/echojobs.js`](../../extension/echojobs.js)), off until the owner turns it on. Tested on one saved page, not yet on the live site |
| Method | the list the page shows (`.listing-shell a[href^="/job/"]`); there is no `__NEXT_DATA__` |
| `job_id` | `echo-` + the last part of the job page's address |
| Interval | 12 h, one page per run |
| Terms | <https://echojobs.io/terms-of-service>, **not read yet** |

## What a job has

Title, company, salary, location, level, and "10h ago", which is when EchoJobs
**added** the job, not when the company posted it. The company's site is known
only when its logo comes from Google's icon service. There is no description, so
flags such as clearance stay empty.

The company's own apply link is only on each job's page. The reader does not open
those, so `job_url` is the EchoJobs page.

The page's `ItemList` data ignores the filters (24 jobs, many outside the US);
don't read it.

## Access

The bot check (Vercel) refused the owner's Chrome on 2026-12-24 ("Failed to
verify your browser", then 403) and let it in on 2026-12-26. Both messages count
as a block: the run stops and shows a problem.

## Is it worth it?

Of the 5 jobs on 2026-12-26 (a holiday week), 1 was clearly new, 2 to 4 were
already in Jobs. The merger compares dates, so an older job that EchoJobs has
just added can appear a second time.

## Not known yet

How a second page of results is addressed: the saved page held all its jobs.
