# levelsfyi (Levels.fyi Jobs)

| | |
|---|---|
| Status | researched 2026-12-10 — verdict: **NO** (host answered 403 during the probe; stopped). Note: the site offers a free MCP server with a `search-jobs` tool that may be the sanctioned route |
| Method | none tested further |
| Company list needed | — |

## What the site is

Levels.fyi is a compensation site with a job board ("70k+ roles";
`totalMatchingJobs: 240850` on `/jobs`). Jobs carry the employer's ATS
apply link and stated base/total pay.

**Unique value vs our sources:** medium: salary data on each job; most
apply links are Greenhouse/Ashby/Lever boards we can already read.

## Access

- **robots.txt** (`User-agent: *`): `Allow: /`; disallows only a few
  salary-add and survey paths. `Content-Signal: search=yes, ai-input=yes,
  ai-train=no`. Its header says agents should use `llms.txt` and the API.
- **llms.txt** (<https://www.levels.fyi/llms.txt>): "search the Levels.fyi
  job board with the MCP tool `search-jobs` (keywords, plus the city,
  companies, job family, level or work arrangement they name), then
  `get-job`"; the MCP server <https://mcp.levels.fyi/> is "free" and "works
  without signing in". The REST API is for compensation data and uses API
  keys (`/auth.md`).
- **Terms** (<https://www.levels.fyi/about/terms.html>): **not read** —
  the request redirected to `/about/terms` and answered **403 with an
  empty body**.
- **Bot protection seen:** `/jobs` → 200 (page JSON with 13 company
  groups, 10 per page, sorted by relevance; fields `title, locations,
  applicationUrl, postingDate, workArrangement, min/maxBaseSalary,
  min/maxTotalSalary`). `/about/terms` → 403. Per our rules we stopped
  requesting the host after the 403.
- **Login:** none for `/jobs`.

## If the owner wants to revisit

The MCP server is JSON-RPC over HTTP POST, which is outside this probe's
GET-only limits, so it was not tried. It is the route the site itself
names for agents; check its terms and whether it allows a scheduled
reader before building. The `/jobs` page sorts by relevance with 10
results and groups by company, so it is a poor feed anyway.

## References

| Link | What | Checked |
|---|---|---|
| <https://www.levels.fyi/robots.txt> | `Allow: /`; points agents to llms.txt | 2026-12-10 |
| <https://www.levels.fyi/llms.txt> | MCP `search-jobs`; free, no sign-in | 2026-12-10 |
| <https://www.levels.fyi/about/terms.html> | 403 (not read) | 2026-12-10 |
| <https://www.levels.fyi/jobs> | page JSON, `totalMatchingJobs` 240850 | 2026-12-10 |
