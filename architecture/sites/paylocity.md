# paylocity (Paylocity Recruiting)

| | |
|---|---|
| Status | built 2026-12-24, **row off until the owner has read the terms** (`sources/paylocity.py`) |
| Method | page data (`window.pageData`) on `https://recruiting.paylocity.com/recruiting/jobs/All/<GUID>` |
| `job_id` | `pcy-` + `JobId` |
| Company list needed | yes (`_companies`) |

## Access

- **Terms:** not read. <https://www.paylocity.com/terms-and-conditions/> shows
  nothing to a program. Read it in a browser before turning the row on.
- No `robots.txt` on the recruiting host (404). No public job feed in the
  developer docs.

## How it is fetched

One request per company returns every job with date, city, country and a remote
mark. Descriptions are blank in the list, so `desc_sig` is blank and the
clearance flags see only the title.

Links in the Jobs sheet name a job, not the company's board. Discovery opens
the job page and takes the GUID from its privacy link; "All Jobs" can lead to
only one brand's part of the board. It does this only while the row is on.

An unknown board or closed job answers 200 with "Job Not Found".

## References

| Link | What | Checked |
|---|---|---|
| <https://developer.paylocity.com> | API docs; no public job feed | 2026-12-24 |
