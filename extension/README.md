# Browser extension

Reads job sites whose bot check you pass by hand (merger repo, D44). It never
solves or clicks a check.

**Now:** "Run now" reads Remote Rocketship page by page in a background tab, up
to `max_pages`, with a pause between pages. If a
bot check appears and doesn't clear within 15 seconds, the badge turns red and
the page is left alone until you pass the check and click **Resume**. The site's
card keeps a history of which runs needed you.

"Check a page" in the side panel says whether a Remote Rocketship
page is a jobs page, a bot check, a block or something else, and what job data
it holds. On a jobs page it lists each job with its company link and marks
it new, already saved or filtered out. Analyzing never saves
anything.

Every run ends by adding the new jobs to today's tab of the scrapers sheet; the
next Scrape run merges them into Jobs. If that fails, **Try saving again** appears.

**Your searches:** set the filters on the site, then click **Add search from open tab**.
Add one per title when a site takes only one title at a time: every run opens each
search in the list from page 1, one after the other, and lists a job found twice once.
The first one replaces the built-in search; **Remove** takes one out. They are kept as
`source.url` in the site's criteria cell (one address, or a list), so every browser uses
them. Versions before 0.21 can't read a list. Sign-ins are not shared: sign in to a site
once in each browser.

**Read on GitHub:** the sites that need no browser. Their cards change the same row of
the `Scrapers` tab: on or off, "Check every" and titles. Nothing runs in this browser.
- Built In, Jobright, Simplify, Dynamite Jobs and the six investor boards keep their
  filters in the address, so they have **Your searches** too (`github.js`).
- Sites with a search box are searched once per title. **Searched by title** shows what
  each title found in the last run.
- The others give one list, and your titles pick from it.

**Titles:** "Jobs to save" has **Edit titles**, for one site or, in the card **Jobs to
save from every site**, for all of them. A site with its own list no longer follows the
default one until you click **Use the default titles**. Only a list you changed is
saved, and a mistake is refused before it reaches the sheet.

**Cards** stay closed while a site is fine and open when it needs you (a bot
check, a problem, or a site still being added); those come first. Click a card's
head to open or close it.

**Run now** reads in a background tab. **Open and read** does the same in a tab you
can see, and leaves it open.

**By itself:** when the site's row in the `Scrapers` tab has `scraper` =
`extension` and `enabled` = TRUE, it runs at `next_run_at` while Chrome is open,
and writes its status to the row. A waiting
check shows as `needs_check`. Edit `next_run_at` to run sooner (noticed within
10 minutes); set `enabled` to FALSE to stop. **Refresh** in the panel reads it at once. The switch in the panel
does the same and updates the sheet.

**Several browsers:** they share everything through the site's row in the `Scrapers`
tab. Each reads the tab when its panel opens, on **Refresh**, and every 10 minutes.

| Shared | Only in one browser |
|---|---|
| Recorded searches, switch, "Check every", criteria | The Google key (paste it once in each) |
| Last run: time, counts, error, waiting bot check | The job list and History in the card |
| Which jobs are saved already | Sign-ins and passed bot checks |
| | "Run automatically in this browser" |

A browser writes `last_started_at` when it starts a site, and the others then leave the
site alone for 15 minutes (a whole interval while a bot check waits).

**Run automatically in this browser**, at the top of the panel, decides whether this
browser starts sites that are due. It is on at first. Leave it on only in the browser
where you are signed in: two browsers that check within the same few seconds can both
start a site. Off, you can still run a site by hand. A site's own switch works for all
browsers at once.

**Check every:** the menu in each card offers 1, 3, 6, 12 or 24 hours or 7 days. It
writes `interval_hours` and moves `next_run_at`. The sheet takes any other
number too, and the menu then shows it.

**Jobs to save** in each card lists the sheet's default criteria with the site's
own changes. They decide which jobs are saved; the search only decides which
jobs the site shows.

Waits vary: the next run comes `interval_hours` ± 20% later, and pages are 5-15
seconds apart. A run stops early once half a page was already read last time,
if the search is sorted newest first.

**Settings:** paste the service account key (JSON or base64) and the Jobs sheet
link. The key's text isn't kept: Chrome stores it as a key that can sign but
not be exported. It still sits unencrypted in the Chrome profile folder, so
treat that folder like `.env`. It asks Google for
read-only access, except while saving jobs or status.

**Sites:** which ones and why is in [`architecture/sites.md`](../architecture/sites.md).
`rocketship.js` reads Remote Rocketship and `echojobs.js` EchoJobs. Only sites with a bot
check or a sign-in belong here; the rest are read on GitHub. A
site without a row in the `Scrapers` tab gets one, turned off, the first time you
run it or use its switch.

**A new site:** add it to `STUDIED` in `sites.js` and to `host_permissions`. It
gets a card that opens its START_URL, can record and open a search, and **Copy report** says how its
pages are built, which is what a reader needs. No jobs are read or saved there
yet.

**Shared rules:** `urls.js` (hosts in `hosts.js`), `location.js`, `criteria.js`, `rows.js` and `rocketship.js`
copy rules from `src/scrapers/`. After changing a rule in Python, run
`python tests/extension_cases.py`, then `npm test` here, and update the
JavaScript until it passes. CI fails if the first step is skipped.

**Install:** open `chrome://extensions`, turn on **Developer mode**, click
**Load unpacked** and pick this folder. After a code change, click its reload
icon there.

**Test:** `npm test` (needs Node 20+ and `google-chrome`; not run in CI).

"Save page" downloads the whole page, which can include your account name if
you are signed in. Trim it before adding it to `tests/pages/`.
