import assert from 'node:assert/strict';
import { after, test } from 'node:test';

import { PAGES, startBrowserTest } from './browser.js';

const [, html] = PAGES.jobs;
const jobsOn = n => [200, html.replaceAll('"id": 2102147', `"id": ${n + 1}102147`)];
const row = { scraper: 'extension', enabled: 'FALSE', interval_hours: '3', status: 'disabled', last_run_at: '', next_run_at: '', last_error: '' };
let chrome = null;
const browser = await startBrowserTest(jobsOn, 2, row);
after(async () => {
  await chrome?.close();
  browser.close();
});
const cell = name => browser.sheet.Scrapers[2][browser.sheet.Scrapers[0].indexOf(name)];
const switchIs = on =>
  chrome.until(`switch ${on}`, () =>
    chrome.evaluate(`document.querySelector('[data-action=switch]:not(:disabled)')?.getAttribute('aria-checked') === '${on}'`));

test('the switch updates the sheet, and later runs stop at known jobs', { timeout: 120_000 }, async () => {
  chrome = await browser.launch();
  await chrome.setUp();
  await switchIs(false);
  assert.equal(browser.loads.length, 0, 'off: nothing runs by itself');

  await chrome.click('switch');
  await chrome.until('enabled in the sheet', async () => cell('enabled') === 'TRUE');
  await switchIs(true);
  await chrome.until('first run', async () => cell('status') === 'ok', 45_000);
  assert.deepEqual(browser.loads, [1, 2]);

  await chrome.click('start');
  await chrome.until('second run', async () => (await chrome.run()).history.length === 2);
  assert.deepEqual(browser.loads, [1, 2, 1], 'page 1 is all known, so page 2 is not opened');

  await chrome.evaluate(`(m => { m.value = '24'; m.dispatchEvent(new Event('change')); })(document.querySelector('[data-site=remoterocketship] [data-action=interval]'))`);
  await chrome.until('24 hours in the sheet', async () => cell('interval_hours') === '24');
  await chrome.until('menu shows it', () => chrome.evaluate("document.querySelector('[data-action=interval]:not(:disabled)')?.value === '24'"));
  const wait = Date.parse(cell('next_run_at').replace(/^'/, '')) - Date.parse(cell('last_run_at').replace(/^'/, ''));
  assert.equal(wait, 24 * 3_600_000, 'the next run moves with it');
  assert.equal(browser.loads.length, 3, 'a longer wait starts nothing');

  await chrome.click('switch');
  await chrome.until('disabled in the sheet', async () => cell('enabled') === 'FALSE');
  await switchIs(false);
  assert.equal(cell('status'), 'disabled');

  browser.sheet.Scrapers[2][browser.sheet.Scrapers[0].indexOf('scraper')] = 'scrapers';
  await chrome.click('switch');
  await chrome.until('refused', async () => /another scraper/.test((await chrome.run()).switchError));
  assert.equal(cell('enabled'), 'FALSE', "another scraper's row is left alone");
});
