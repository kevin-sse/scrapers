# Browser extension

Reads job sites whose bot check you pass by hand (merger repo, D44). It never
solves or clicks a check.

**Now:** the side panel's "Analyze this page" says whether a Remote Rocketship
page is a jobs page, a bot check, a block or something else, and what job data
it holds. On a jobs page it lists each job with its company link. It saves
nothing to the sheets yet.

`urls.js` and `rocketship.js` copy rules from `src/scrapers/`. Change both
together; `tests/pages/rocketship.json` holds the Python parser's results.

**Install:** open `chrome://extensions`, turn on **Developer mode**, click
**Load unpacked** and pick this folder. After a code change, click its reload
icon there.

**Test:** `npm test` (needs Node 20+ and `google-chrome`; not run in CI).

"Save page" downloads the whole page, which can include your account name if
you are signed in. Trim it before adding it to `tests/pages/`.
