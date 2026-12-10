# web3career (Web3.career)

| | |
|---|---|
| Status | researched 2026-12-10 — verdict: **NO** (Cloudflare challenge) |
| Method | none. List pages answered, but the terms page answered with a Cloudflare challenge, so probing stopped |
| Company list needed | no |

## What the site is

A large crypto / web3 job board (part of the Bondex ecosystem). Its API page
claims "Free access to 103,922 Web3 job listings". Many listings are at
crypto exchanges and trading firms (Zscaler, Alpaca, FalconX, BitGo, DV
Trading in the sample), some outside web3.

**Unique value vs our sources:** low to medium: crypto companies that may
not be on our ATS lists, but web3 is a narrow slice of software jobs.

## Access

- **robots.txt** (`User-agent: *`): disallows only `/metrics*`.
- **Terms**: `GET /legal` → **403** with `cf-mitigated: challenge`
  ("Just a moment... Enable JavaScript and cookies to continue"). Terms not
  read. Probing of the host stopped there (two requests already in flight
  in the same batch completed: `/dev+remote-jobs` → 200,
  `/web3-jobs-api` → 200).
- **API**: <https://web3.career/web3-jobs-api> offers a JSON API, but it
  needs a token obtained by signing up. Not used.
- Home and `/dev+remote-jobs` → 200 HTML with one `JobPosting` JSON-LD
  block per job (`datePosted`, `description`, …); newest posts were from
  2026-12-08.

## How it would be fetched

Not designed: Cloudflare challenges plain requests on at least some paths,
and the free API needs a sign-up token.

## Risks and solutions

Challenge pages mean the site may block us at any time; getting past them
would be a workaround. None tried.

## Plan

None. If the owner wants web3 jobs, the signed-up API token is the honest
route (owner action). Effort then: S.

## References

| Link | What | Checked |
|---|---|---|
| <https://web3.career/robots.txt> | only `/metrics*` disallowed | 2026-12-10 |
| <https://web3.career/legal> | 403 Cloudflare challenge | 2026-12-10 |
| <https://web3.career/web3-jobs-api> | API needs a sign-up token | 2026-12-10 |
| <https://web3.career/dev+remote-jobs> | 200, JobPosting JSON-LD per job | 2026-12-10 |
