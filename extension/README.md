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

After a run, **Save** adds the new jobs to today's tab of the scrapers sheet;
the next Scrape run merges them into Jobs.

**By itself:** when the site's row in the `Scrapers` tab has `scraper` =
`extension` and `enabled` = TRUE, it runs at `next_run_at` while Chrome is open,
saves new jobs without a click, and writes its status to the row. A waiting
check shows as `needs_check`. Edit `next_run_at` to run sooner (noticed within
10 minutes); set `enabled` to FALSE to stop. The switch in the panel
does the same and updates the sheet.

Waits vary: the next run comes `interval_hours` ± 20% later, and pages are 5-15
seconds apart. A run stops early once half a page was already read last time.

**Settings:** paste the service account key (JSON or base64) and the Jobs sheet
link. The key's text isn't kept: Chrome stores it as a key that can sign but
not be exported. It still sits unencrypted in the Chrome profile folder, so
treat that folder like `.env`. It asks Google for
read-only access, except while saving jobs or status.

**A new site:** add its address to `STUDIED` in `sites.js` and to
`host_permissions`. "Check a page" then reports how its pages are built, which is
what a reader needs. Nothing is read or saved there yet.

**Shared rules:** `urls.js`, `location.js`, `criteria.js`, `rows.js` and `rocketship.js`
copy rules from `src/scrapers/`. After changing a rule in Python, run
`python tests/extension_cases.py`, then `npm test` here, and update the
JavaScript until it passes. CI fails if the first step is skipped.

**Install:** open `chrome://extensions`, turn on **Developer mode**, click
**Load unpacked** and pick this folder. After a code change, click its reload
icon there.

**Test:** `npm test` (needs Node 20+ and `google-chrome`; not run in CI).

"Save page" downloads the whole page, which can include your account name if
you are signed in. Trim it before adding it to `tests/pages/`.
