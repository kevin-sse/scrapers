# kellogg-boards (Kellogg CMC Library "Startup Job Boards" guide)

| | |
|---|---|
| Status | researched 2026-12-10 — not a job source; a list of candidate boards |
| Source | <https://library.kellogg.northwestern.edu/startups/jobboards> (guide last updated 2026-11-23) |
| Method | read once by hand; nothing to fetch on a schedule |

## What it is

A Kellogg School of Management library guide listing startup job boards in
two groups: VC portfolio job boards and general startup boards. 32 entries
(31 external links plus Northwestern's own "The Garage" board). None were
researched here; the notes are the guide's own description or the URL.

"In registry" = a row in `merger/registry/job-sites.csv` (checked
2026-12-10).

## Jobs at portfolio companies

| Board | URL | Note | In registry |
|---|---|---|---|
| a16z Portfolio Jobs | <https://portfoliojobs.a16z.com/jobs> | VC portfolio board | yes |
| Bessemer Portfolio Jobs | <https://jobs.bvp.com/> | VC portfolio board | yes |
| Chicago Ventures | <https://www.chicagoventures.com/jobs> | Chicago seed VC portfolio | no |
| Impact Engine | <https://www.theimpactengine.com/jobs> | impact-investing VC portfolio | no |
| Lerer Hippeau | <https://jobs.lererhippeau.com/> | NYC early-stage VC portfolio | no |
| LLR Partners | <https://portfoliojobs.llrpartners.com/jobs> | growth-equity portfolio | no |
| NEA | <https://careers.nea.com/> | large VC portfolio | no |
| Sequoia | <https://www.sequoiacap.com/jobs/> | VC portfolio board | yes |
| Work at a Startup (YC) | <https://www.workatastartup.com/> | "400+ vetted startups" | yes (login) |

## Startup job boards

| Board | URL | Note | In registry |
|---|---|---|---|
| Built In Chicago / LA / NYC / SF / Seattle | builtinchicago.org, builtinla.com, builtinnyc.com, builtinsf.com, builtinseattle.com | city editions of Built In | yes (as Built In) |
| CrunchBoard (TechCrunch) | <http://www.crunchboard.com/jobs/> | tech job board | no |
| F6S Jobs | <https://www.f6s.com/jobs> | startup network jobs | no |
| The Garage at Northwestern | (Northwestern-internal link) | student startup jobs | no (not relevant) |
| Midwest Startups | <https://jobs.midweststartups.com/> | Midwest startup jobs | no |
| Next Play | <https://nextplay.so/jobs> | startup network; paid extras | no |
| Omna Search job board | <https://jobboard.omnasearch.com/> | startup/tech/VC roles; also a newsletter (omna.substack.com) | no |
| Open Roles at Early Stage Startups | Notion page (Todd Goldberg and Rahul Vohra's angel fund) | angel-portfolio list | no |
| Purpose Jobs | <https://www.purpose.jobs/discover/jobs> | Midwest startup and tech jobs | no |
| Remote Startups Hiring Now | Google Sheet compiled by Remotive | static list | no (Remotive API is) |
| StartuPage | <https://startupa.ge/> | startups for sale, jobs, investors | no |
| StartupJobs.nyc | <https://startupjobs.nyc/browse> | curated NYC startup roles | no |
| StillHiring.today | <https://stillhiring.today> | community list of companies still hiring | no |
| Torch Capital Talent Connect | <https://talentconnect.torchcapital.vc/browse/jobs> | VC portfolio board | no |
| VentureFizz | <https://venturefizz.com/jobs> | startup tech jobs (Boston-centred) | no |
| VentureLoop | <https://www.ventureloop.com/> | VC-backed company jobs | yes |
| Welcome to the Jungle | <https://us.welcometothejungle.com/> | ex-Otta | yes (browser) |
| Wellfound | <https://wellfound.com/jobs> | ex-AngelList Talent | yes (browser) |

## Most promising new candidates

Picked for US software roles at small companies, and for being likely to use
a portfolio-board platform (Getro or Consider) that the registry's existing
"portfolio jobs, page-json" rows already handle. Platform is a guess from the
URL shape; verify each.

1. **NEA** (`careers.nea.com`): one of the largest VC portfolios.
2. **Lerer Hippeau** (`jobs.lererhippeau.com`): many seed/Series A startups.
3. **LLR Partners** (`portfoliojobs.llrpartners.com`): same URL shape as a16z.
4. **Torch Capital Talent Connect** (`talentconnect.torchcapital.vc`).
5. **Purpose Jobs** or **Next Play**: broader startup boards; check for an API.

Lower value: Built In city sites (already covered by builtin.com), static
lists (Remote Startups sheet, StillHiring.today, Notion page) suit company
discovery more than job reading.

## References

| Link | What | Checked |
|---|---|---|
| <https://library.kellogg.northwestern.edu/startups/jobboards> | the guide | 2026-12-10 |
| `merger/registry/job-sites.csv` | registry rows compared | 2026-12-10 |
