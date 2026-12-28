// Two browsers that share nothing but the sheet.
import assert from 'node:assert/strict';
import { after, test } from 'node:test';

import { PAGES, startBrowserTest } from './browser.js';

const row = {
  scraper: 'extension', enabled: 'FALSE', interval_hours: '3', status: 'disabled',
  last_run_at: '', next_run_at: '', last_counts: '', last_error: '', last_started_at: '',
};
const SEARCH = 'https://www.remoterocketship.com/remote-jobs/?page=1&sort=DateAdded&jobTitle=Backend+Engineer';
const browser = await startBrowserTest(() => PAGES.jobs, 1, row);
const open = [];
after(async () => {
  await Promise.all(open.map(b => b.close()));
  browser.close();
});
const at = name => browser.sheet.Scrapers[0].indexOf(name);
const cell = name => browser.sheet.Scrapers[2][at(name)];
const setCell = (name, value) => (browser.sheet.Scrapers[2][at(name)] = value);
const card = b => b.evaluate("document.querySelector('[data-site=remoterocketship]').textContent");
const refresh = async b => {
  await b.until('refresh is ready', () => b.evaluate("(r => !r.disabled && (r.click(), true))(document.querySelector('#refresh'))"));
  await b.until('refreshed', () => b.evaluate("!document.querySelector('#refresh').disabled"));
};
const switchHere = async (b, on) => {
  await b.evaluate("document.querySelector('#here-switch').click()");
  await b.until(`runs here: ${on}`, () => b.evaluate(`document.querySelector('#here-switch').getAttribute('aria-checked') === '${on}'`));
};
const shows = (b, text) => b.until(text, async () => (await card(b)).includes(text));

test('a search, a switch and a run in one browser show in the other after Refresh', { timeout: 120_000 }, async () => {
  const one = await browser.launch('one');
  open.push(one);
  await one.setUp();
  const two = await browser.launch('two');
  open.push(two);
  await two.setUp();
  await shows(two, 'Your searches (built-in)');

  await one.evaluate(`chrome.tabs.create({ url: '${SEARCH}' }).then(() => {})`);
  await one.until('recorded', async () => {
    await one.click('record');
    return JSON.parse(cell('criteria')).source.url === SEARCH;
  });
  assert.equal(JSON.parse(cell('criteria')).source.max_pages, 1, 'the rest of the cell stays');
  await refresh(two);
  await shows(two, 'Your searches (1, recorded in your sheet)');
  await shows(two, 'Backend Engineer');

  await one.click('start');
  await one.until('done', async () => (await one.run()).state === 'done' && cell('last_run_at') !== '');
  assert.equal(cell('status'), 'disabled', 'a run by hand does not look like an automatic one');
  // The other browser ran nothing itself, so any run is news there.
  await refresh(two);
  await shows(two, 'Last run in another browser');
  await shows(two, 'fetched 3');
  assert.ok(!(await card(one)).includes('another browser'), 'its own run is shown as its own');

  await switchHere(two, false); // by hand it still runs
  await two.click('start');
  await two.until('done', async () => (await two.run()).state === 'done');
  assert.equal(new URL(SEARCH).search, browser.addresses.at(-1), 'the other browser opens the same search');
});

test('a browser does not start a site that another one is reading', { timeout: 60_000 }, async () => {
  const [, two] = open;
  const loads = browser.loads.length;
  await switchHere(two, true);
  await two.until('all written', async () => (await two.run()).pending === null);
  await two.evaluate(`chrome.storage.local.get().then(all => {
    const run = all['run:remoterocketship'];
    run.startedAt -= 7200000;
    run.schedule.readAt -= 7200000;
    return chrome.storage.local.set({ 'run:remoterocketship': run });
  })`);
  setCell('last_run_at', new Date(Date.now() - 4 * 3_600_000).toISOString());
  setCell('next_run_at', new Date(Date.now() - 3_600_000).toISOString());
  setCell('last_started_at', new Date(Date.now() - 2 * 60_000).toISOString());
  setCell('enabled', 'TRUE');
  const tick = () => two.evaluate("chrome.runtime.sendMessage({ action: 'tick' }).catch(() => {})");
  await tick();
  await two.until('row read', async () => (await two.run()).schedule.active);
  await tick();
  await new Promise(resolve => setTimeout(resolve, 2_000));
  assert.equal(browser.loads.length, loads, 'the other browser is on it');

  setCell('last_started_at', new Date(Date.now() - 20 * 60_000).toISOString()); // it never came back
  await switchHere(two, false);
  await refresh(two);
  await tick();
  await shows(two, 'On, but not in this browser');
  await new Promise(resolve => setTimeout(resolve, 2_000));
  assert.equal(browser.loads.length, loads, 'switched off in this browser');
  assert.equal(cell('enabled'), 'TRUE', 'the other browsers are not affected');

  await switchHere(two, true);
  await two.until('takes over', async () => {
    await tick();
    return browser.loads.length > loads;
  });
});

test('a search recorded before it was kept in the sheet moves there', { timeout: 60_000 }, async () => {
  const [one] = open;
  setCell('criteria', '{"source":{"max_pages":1}}');
  await one.evaluate(`chrome.storage.local.set({ 'search:remoterocketship': { url: '${SEARCH}', recordedAt: 1 } })`);
  await one.until('all written', async () => (await one.run()).pending === null);
  await refresh(one);
  assert.equal(JSON.parse(cell('criteria')).source.url, SEARCH);
  assert.equal(await one.evaluate("chrome.storage.local.get().then(s => 'search:remoterocketship' in s)"), false);
});
