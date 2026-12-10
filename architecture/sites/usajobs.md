# usajobs (USAJOBS)

| | |
|---|---|
| Status | researched 2026-12-10 — verdict: **KEY** (official Job Search API; free key the owner must request at developer.usajobs.gov) |
| Method | JSON API `GET https://data.usajobs.gov/api/search`, headers `Host`, `User-Agent` (the email the key was issued to), `Authorization-Key` |
| Company list needed | no |

## What the site is

The US federal government's job site. All postings are real agency
vacancies, and almost all require US citizenship. IT roles are series
**2210** (Information Technology Management, "IT Specialist" with
parentheticals such as APPSW, SYSADMIN, INFOSEC, NETWORK); some are fully
remote.

**Unique value vs our sources:** high. Federal jobs appear on none of our
boards or ATS feeds, and they come with clearance/citizenship facts that
feed our flags.

## Access

- **Host unreachable from this machine:** `www.usajobs.gov`,
  `data.usajobs.gov` (and `www.opm.gov`) failed with `SSL_ERROR_SYSCALL`
  before the TLS handshake, 3 tries. Other hosts worked, so this looks like
  this machine's network path. robots.txt and terms were not read here;
  recheck from a GitHub Actions runner.
- **API docs** (found by web search; the pages themselves could not be
  loaded here):
  - <https://developer.usajobs.gov/Guides/Authentication>: requests must
    carry three headers — `Host: data.usajobs.gov`, `User-Agent` (the email
    used to request the key), `Authorization-Key` (the API key "you were
    provided when requesting access").
  - <https://developer.usajobs.gov/Tutorials/Search-Jobs>: base URL
    `https://data.usajobs.gov/api/search`; example filter
    `?JobCategoryCode=2210`.
  - Key request: <https://developer.usajobs.gov/APIRequest/Index> (free;
    not done — owner action).
- **Login:** none beyond the key.

## How it would be fetched

```
GET https://data.usajobs.gov/api/search?JobCategoryCode=2210&RemoteIndicator=True&DatePosted=1&ResultsPerPage=500
Host: data.usajobs.gov
User-Agent: <owner's registered email>
Authorization-Key: <key from GitHub secrets>
```

- `RemoteIndicator` is the remote filter as remembered from the API
  reference; it could not be confirmed here. Confirm against
  <https://developer.usajobs.gov/API-Reference/GET-api-Search> when the key
  arrives; if absent, filter on `PositionLocation` containing
  "Anywhere in the U.S. (remote job)".
- Response: `SearchResult.SearchResultItems[].MatchedObjectDescriptor` with
  `PositionID, PositionTitle, PositionURI, ApplyURI, OrganizationName,
  DepartmentName, PositionLocation[], JobCategory[{Code}],
  PositionRemuneration[{MinimumRange, MaximumRange, RateIntervalCode}],
  PublicationStartDate, ApplicationCloseDate, UserArea.Details
  (WhoMayApply, SecurityClearance, TeleworkEligible, RemoteIndicator)`.
- Keep software roles by title/parenthetical (APPSW, SYSANALYSIS, DEVOPS,
  data) — 2210 also covers help desk and policy roles.
- `job_id` would be `usa-` + `MatchedObjectId`; `job_url` = `PositionURI`.
- Volume (estimate, unmeasured): a few remote 2210 software postings a day
  nationwide; many 2210 postings are on-site or telework-only. Suggested
  interval: 24 h with `DatePosted=2` (window overlaps; the API is not a
  rolling feed).

## Risks and solutions

| Risk | Handling |
|---|---|
| Needs a key and the owner's email in `User-Agent` | Owner requests key; store both as GitHub secrets (like Adzuna) |
| Host not reachable from this machine | Test from the Actions runner first |
| Most jobs need citizenship / clearance | Fill flags from `WhoMayApply` and `SecurityClearance` |

## Plan

- Adapter: **JSON API with key**. Effort: **S**.
- Done when: key issued; one run returns 2210 remote jobs posted in the
  last day; flags set from the clearance field.

## References

| Link | What | Checked |
|---|---|---|
| <https://developer.usajobs.gov/Guides/Authentication> | three required headers (via web search) | 2026-12-10 |
| <https://developer.usajobs.gov/Tutorials/Search-Jobs> | `/api/search`, `JobCategoryCode=2210` example (via web search) | 2026-12-10 |
| <https://developer.usajobs.gov/API-Reference/GET-api-Search> | parameter list — not loaded, confirm `RemoteIndicator` | 2026-12-10 |
| <https://www.usajobs.gov/robots.txt> | not reachable from here | 2026-12-10 |
