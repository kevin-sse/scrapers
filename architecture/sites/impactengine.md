# impactengine (Impact Engine portfolio jobs)

| | |
|---|---|
| Status | **live** 2026-12-10 as a company-discovery page (discovery `pages` finder, default list) |
| Method | plain HTTP; static Squarespace page, links in the HTML |
| Company list needed | no |

## What the site is

Impact Engine is a Chicago impact-investing VC. Its jobs page on
**Squarespace** is written by hand: "a snippet of job postings currently
available across our portfolio companies, which is updated on a monthly
basis." On 2026-12-10 it showed **16 featured jobs** (one software-ish:
"Director of Data Engineering", Measurabl, Remote) and ~40 links to
portfolio companies' own job boards. It also links Lumos Capital's Getro
board (`lumoscapitalgroup.getro.com`).

## How it would be fetched

```
GET https://www.theimpactengine.com/jobs
```

- Featured jobs: `<p><a href="{apply URL}">{title}</a>, {company} ({location})</p>`.
- Portfolio boards: `{company} | {city}` linked to each company's board.
  ATS links seen: Greenhouse (`afresh`, `carbondirect`, `midihealth`,
  `workithealth`, `candidly`), Ashby (`kin`), Workable (`borrowell`,
  `canceriq`, `elvie`), Rippling, Breezy, Paylocity, ADP, isolvedhire.
- Remote/US: free text only. No dates. ~1 remote-US software job a month.

## Risks and solutions

| Risk | Handling |
|---|---|
| Tiny, monthly, hand-edited | Not a job source. Read once; add the Greenhouse/Ashby/Workable boards to `_companies` |
| Many links are company career pages, not ATS | Skip those, or let the YC-style website check find their ATS |

## Plan

- No scraper. One-time discovery read. Effort: **XS**.

Fixture: `tests/fixtures/impactengine.html` — 5 featured jobs trimmed from
`https://www.theimpactengine.com/jobs`.

## References

| Link | What | Checked |
|---|---|---|
| <https://www.theimpactengine.com/jobs> | 16 featured jobs, ~40 portfolio board links | 2026-12-10 |
