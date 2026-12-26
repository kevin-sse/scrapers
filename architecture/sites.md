# Job sites: our own list

Which job sites we read, how, and why the others are left out. Made on
2026-12-23 from our survey of 122 sites (merger repo,
`registry/job-sites.csv`), a fresh request to 46 of them, and TheirStack's
[100 largest sources](https://theirstack.com/en/docs/data/job/sources) (of
385,345; the rest are mostly single companies' pages).

**Kept:** sites with remote software jobs open to people in the US, including
worldwide boards. **Left out:** boards for one other country or for Europe.
How each site is read is on its page in [sites/](sites/); this list says where
it stands. `python -m scrapers find-sites` looks for sites not named here.

## 1. Read on GitHub, no Chrome needed

They answer plain requests, so they stay there: they also run while Chrome is
closed. The numbers are new matching jobs a day on 2026-12-23.

| Site | A day | Site | A day |
|---|---|---|---|
| jobright.ai | 86.6 | weworkremotely.com | 0.8 |
| himalayas.app | 20.2 | remoteok.com | 0.7 |
| simplify.jobs | 18.1 | jobs.greylock.com | 0.6 |
| builtin.com | 14.1 | dynamitejobs.com | 0.6 |
| jobs.workable.com | 9.6 | jobs.a16z.com | 0.4 |
| remotefirstjobs.com | 8.1 | news.ycombinator.com | 0.3 |
| jobicy.com | 5.3 | topstartups.io | 0.2 |
| ashbyhq.com (company boards) | 4.5 | remotive.com | 0.0 |
| greenhouse.io (company boards) | 1.9 | workingnomads.com | 0.0 |
| 4dayweek.io | 1.8 | djangojobs.net | 0.0 |
| lever.co (company boards) | 1.1 |  |  |

Added on 2026-12-24, matching jobs seen that day in brackets:
freshremoteroles.com (26 in 7 days, 9 new to us), tryremotely.com (5 in 17
hours, 1 new), whoshiringdevs.com (3 in 20 hours, all new), startup.jobs (55 in
7 days, about 11 new), jobgether.com (back after its API refused us; 90).

Used only to find companies: thatstartupjob.com, theimpactengine.com.

## 2. Read by the Chrome extension

| Site | Status | Notes |
|---|---|---|
| remoterocketship.com | built, switched off by 2026-12-25; gave 13.1 a day | Its [terms](https://www.remoterocketship.com/terms) (section 5) prohibit scraping and automated browser sessions; the owner decides whether to keep it |
| jobs.accel.com, jobs.generalcatalyst.com, jobs.khoslaventures.com, jobs.insightpartners.com, jobs.lererhippeau.com | reader built 2026-12-23, not tried on the live sites | Investors' boards on Getro ([getro.md](sites/getro.md)). They answered plain requests on 2026-12-10 and refuse them now (403) |
| purpose.jobs | reader built and tested on its real page | Same platform. It still answers plain requests, so it could move to GitHub |

Added to the extension, waiting for a page report:

| Site | Why |
|---|---|
| echojobs.io | software jobs only. Its bot check refused the owner's Chrome on 2026-12-24; the page opened normally on 2026-12-26 (HTTP 200). It has no `__NEXT_DATA__`, so a reader needs a saved page, and its terms read first |

Their terms could not be read from here (the pages refuse automated requests).
Read them in the browser before turning a site on.

## 3. Only through TheirStack

LinkedIn supplied 565 and Indeed 71 of our 737 TheirStack jobs. These boards
stay with TheirStack: they refuse automated readers, and a LinkedIn or Indeed account could be banned.

linkedin.com, indeed.com, glassdoor.com, ziprecruiter.com, monster.com, careerbuilder.com, simplyhired.com, theladders.com, serpapi.com, theirstack.com, linkup.com.

## 4. Good sites we leave alone

| Site | Why |
|---|---|
| wellfound.com | [terms](https://wellfound.com/terms) forbid any automated system; answers 403 |
| dice.com | [terms](https://www.dice.com/about/terms-and-conditions) (8.2) and `robots.txt` forbid it; mostly staffing firms |
| trueup.io | [terms](https://www.trueup.io/terms) (10): no automated use for any purpose |
| jobs.sequoiacap.com, jobs.lsvp.com, jobs.firstround.com, jobs.bvp.com, jobs.kleinerperkins.com, careers.nea.com | run by consider.com, whose [terms](https://consider.com/legal/terms) forbid automated access |
| welcometothejungle.com, otta.com | terms forbid scraping |
| hiring.cafe, hiringcafe.com | `robots.txt` closes its search pages |

## 5. New sites to try next

Launched in 2026. Both answer plain requests; read their terms before building.

| Site | What it has | Feed |
|---|---|---|
| findatechjob.dev | 26,553 tech jobs, 12,692 remote | none seen |
| getdataengineeringjobs.com | 3,752 data engineering jobs, 1,031 remote | none seen |

Checked on 2026-12-24 and not built:

- **anywhereroles.com:** its feed repeats Himalayas, Jobicy and Remote First
  Jobs, which we read. Its one other source, tryremotely.com, is read directly.
- **remotedevwork.com:** the feed gives no country and holds about 1 hour of
  jobs; its [terms](https://remotedevwork.com/terms) forbid reading the pages,
  where the country is.

Looked at and left: freehire.me, livejobindex.com, remotejobs.place (their front
pages show no jobs without scripts), rolesweep.com and getchayan.com (paid parts),
vcbacked.co and employbl.com (bot check).

**Finding more:** run `python -m scrapers find-sites --days 30` once a month. It
lists job sites launched on Hacker News and hosts that several companies in our
Jobs sheet use, leaves out every site named in this file, checks `robots.txt`
and takes a first look. It changes nothing. Add each site you judge to this
file, also the rejected ones, so it isn't listed again.

## 6. Readable, not worth building yet

| Site | Survey note |
|---|---|
| dailyremote.com | HTML cards |
| nodesk.co | engineering RSS |
| ycombinator.com | data-page JSON ~26 jobs, no paging |
| portfoliojobs.llrpartners.com | Getro board; filtered first page readable |
| jobs.midweststartups.com | Getro board; discovery only |
| hiretechladies.com | under 1/day |
| talent.com | re-listed paid ads |
| adzuna.com | site 403 (CloudFront); API built, off |
| jooble.org | KEY: POST API needs a free key; site 403 Cloudflare |
| careerjet.com | KEY: partner API needs a free publisher key; site behind Turnstile |
| usajobs.gov | KEY: official API needs a free key and registered email; federal IT (2210) |
| web3.career, larajobs.com | answer plain requests again since 2026-12-23; crypto and Laravel jobs only |

## 7. Left out

- **Refuse automated readers, or need an account:** snagajob.com, themuse.com, getwork.com, levels.fyi, teamblind.com, tealhq.com, workatastartup.com, underdog.io, ventureloop.com, remote.co, flexjobs.com, virtualvocations.com, remotees.com, remote.io, turing.com, toptal.com, golang.cafe, rustjobs.dev, rubyonremote.com, cryptojobslist.com, aijobs.net, climatebase.org, idealist.org, powertofly.com, diversifytech.co, zippia.com, hnhiring.com, wearedistributed.org, venturefizz.com, talentconnect.torchcapital.vc, f6s.com, jobboard.omnasearch.com, stillhiring.today.
- **Too few US remote software jobs, or closed:** keyvalues.com, indexventures.com, justremote.co, arc.dev, jobspresso.co, remote.com, remoteleads.io, gun.io, python.org, vuejobs.com, elixirjobs.net, functional.works-hub.com, jsremotely.com, reactjobs.io, authenticjobs.com, news.ycombinator.com, chicagoventures.com, nextplay.so, startupjobs.nyc, crunchboard.com.
- **Did not answer from here:** pangian.com, remotewoman.com, remotehub.com.
- **Not for the US:** euremotejobs.com, arbeitnow.com.

## 8. TheirStack's 100 largest sources

| Kind | Domains |
|---|---|
| Covered above | indeed.com, linkedin.com, startup.jobs, builtin.com, welcometothejungle.com, otta.com, workable.com, greenhouse.io, grnh.se, lever.co, ashbyhq.com, adzuna.com, careerjet.com, talent.com, jooble.org, usajobs.gov |
| Other countries, ignored | naukri.com, naukrigulf.com, infojobs.net, infojobs.it, infojobs.com.br, seek.com.au, seek.com, mhlw.go.jp, jobop-recruitment.jp, job-medley.com, join.com, softgarden.de, arbeitsagentur.de, xing.com, gohiring.com, gupy.io, pandape.com.br, pandape.com, jobbol.com.br, solides.com.br, computrabajo.com, talenteca.com, hellowork.com, adzuna.fr, mycareersfuture.gov.sg, jobsgo.vn, incruit.com, jobbank.gc.ca, arbetsformedlingen.se, intervieweb.it |
| US, but not software jobs | governmentjobs.com, schoolspring.com, applitrack.com, apploi.com, harri.com, hireology.com, careerplug.com, workstream.us, jobappnetwork.com, amazon.jobs, hcahealthcare.com, marriott.com |
| Hiring software companies use for their own pages, seen in our jobs | applytojob.com, rippling.com, paylocity.com, myworkdayjobs.com, breezy.hr, bamboohr.com, adp.com, paycomonline.net, isolvedhire.com, teamtailor.com, applicantpro.com, smartrecruiters.com, recruitee.com, icims.com, ultipro.com, jobvite.com, taleo.net, recruitingbypaycor.com |
| The same, not seen in our jobs | oraclecloud.com, dayforcehcm.com, hrmdirect.com, csod.com, eightfold.ai, ukg.net, myworkdaysite.com, avature.net, saashr.com, brassring.com, careers-page.com, appone.com |
| Ad and tracking links, not places to read jobs | appcast.io, arwrk.net, recruitics.com, jobsyn.org, contacthr.com, betterteam.com, jobsync.io, jobster.com, jometer.com, talentdetection.com, thejobnetwork.com, aplitrak.com, equest.com |

The hiring-software row was the real gap. On 2026-12-24 we added applytojob.com
([jazzhr.md](sites/jazzhr.md)) and built paylocity.com, which stays off until its
terms are read ([paylocity.md](sites/paylocity.md)). rippling.com answers plain
requests with a bot check (403), so it isn't read.
