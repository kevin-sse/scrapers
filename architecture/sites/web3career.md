# web3career (Web3.career)

| | |
|---|---|
| Status | researched 2026-12-10 — verdict: **NO** (Cloudflare challenge) |
| Method | none. List pages answered; Cloudflare challenges some paths |
| Company list needed | no |

## What the site is

A large crypto / web3 job board (part of the Bondex ecosystem). Its API page
claims "Free access to 103,922 Web3 job listings". Many listings are at
crypto exchanges and trading firms (Zscaler, Alpaca, FalconX, BitGo, DV
Trading in the sample), some outside web3.

**Unique value vs our sources:** low to medium: crypto companies that may
not be on our ATS lists, but web3 is a narrow slice of software jobs.

## Access

- **API**: <https://web3.career/web3-jobs-api> offers a JSON API, but it
  needs a token obtained by signing up. Not used.
- Home and `/dev+remote-jobs` → 200 HTML with one `JobPosting` JSON-LD
  block per job (`datePosted`, `description`, …); newest posts were from
  2026-12-08.

## How it would be fetched

Not designed: Cloudflare challenges plain requests on at least some paths,
and the free API needs a sign-up token.

## Risks and solutions

Challenge pages mean plain requests may stop working at any time.

## Plan

None. If web3 jobs are wanted, use the signed-up API token. Effort then: S.

## References

| Link | What | Checked |
|---|---|---|
| <https://web3.career/web3-jobs-api> | API needs a sign-up token | 2026-12-10 |
| <https://web3.career/dev+remote-jobs> | 200, JobPosting JSON-LD per job | 2026-12-10 |
