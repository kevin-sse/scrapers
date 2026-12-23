import assert from 'node:assert/strict';
import { after, test } from 'node:test';

import { PAGES, startBrowserTest } from './browser.js';

const HOUR_MS = 3_600_000;
const EMPTY_CELLS = { status: 'stale', last_run_at: '', next_run_at: '', last_tab: '', last_counts: '', last_error: '' };
let page = 'jobs';
let chrome = null;
const row = { scraper: 'extension', enabled: 'TRUE', interval_hours: '3', ...EMPTY_CELLS };
const browser = await startBrowserTest(() => PAGES[page], 1, row);
after(async () => {
  await chrome?.close();
  browser.close();
});
const cells = () => {
  const [header, , values] = browser.sheet.Scrapers;
  return Object.fromEntries(header.map((name, i) => [name, values[i]]));
};
const setCell = (name, value) => {
  browser.sheet.Scrapers[2][browser.sheet.Scrapers[0].indexOf(name)] = value;
};
const tick = () => chrome.evaluate("chrome.runtime.sendMessage({ action: 'tick' }).catch(() => {})");
/** As if the last run started, and the row was last read, an hour ago. */
const anHourLater = () => chrome.evaluate(`chrome.storage.local.get().then(all => {
  const run = all['run:remoterocketship'];
  run.startedAt -= ${HOUR_MS};
  run.schedule.readAt -= ${HOUR_MS};
  return chrome.storage.local.set({ 'run:remoterocketship': run });
})`);

test('runs when due, saves, reports, and waits for the next time', { timeout: 120_000 }, async () => {
  chrome = await browser.launch();
  await chrome.setUp(); // no click on Run now
  await chrome.until('status ok', async () => cells().status === 'ok');
  const first = cells();
  assert.equal(first.last_counts, 'fetched 3 · matched 2 · new 1');
  assert.equal(Date.parse(first.next_run_at) - Date.parse(first.last_run_at), 3 * HOUR_MS);
  assert.deepEqual(browser.sheet[first.last_tab].slice(1).map(r => r[0]), ["'rr-21021477"]);
  assert.match((await chrome.run()).message, /Saved 1 to the/);
  assert.equal(first.criteria, '{"source":{"max_pages":1}}', 'your own cells stay as they are');

  await anHourLater();
  await tick();
  await chrome.until('row read again', async () => Date.now() - (await chrome.run()).schedule.readAt < 60_000);
  assert.equal(browser.loads.length, 1, 'not due yet');

  page = 'check';
  setCell('next_run_at', first.last_run_at); // you ask for an earlier run
  await anHourLater();
  await tick();
  await chrome.until('needs_check', async () => cells().status === 'needs_check', 35_000);
  assert.equal(cells().last_run_at, first.last_run_at, 'a waiting check is not a run');
  assert.equal(await chrome.badge(), '1');
  await anHourLater();
  await tick();
  assert.equal(browser.loads.length, 2, 'no new visit while a check waits');

  await chrome.click('stop');
  await chrome.until('stopped', async () => cells().last_error === 'Stopped.');
  assert.ok(Date.parse(cells().next_run_at) > Date.now(), 'Stop does not start it again at once');
  assert.equal(browser.sheet[first.last_tab].length, 2);

  const minutesAhead = from => Math.round((Date.parse(cells().next_run_at) - from) / 60_000);
  await chrome.until('Test button', () => chrome.evaluate("Boolean(document.querySelector('[data-action=test]'))"));
  await chrome.click('test');
  await chrome.until('5 minutes', async () => minutesAhead(Date.now()) === 5);
  page = 'jobs';
  setCell('next_run_at', first.last_run_at); // as if the 5 minutes are over
  await anHourLater();
  await tick();
  await chrome.until('test run', async () => cells().status === 'ok');
  assert.equal(minutesAhead(Date.parse(cells().last_run_at)), 5);
  assert.equal((await chrome.run()).testRuns, 2);
  await chrome.until('Reset button', () => chrome.evaluate("Boolean(document.querySelector('[data-action=reset]'))"));
  await chrome.click('reset');
  await chrome.until('3 hours', async () => minutesAhead(Date.parse(cells().last_run_at)) === 180);
});
