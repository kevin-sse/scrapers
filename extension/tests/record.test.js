import assert from 'node:assert/strict';
import { after, test } from 'node:test';

import { PAGES, startBrowserTest } from './browser.js';

const SEARCH = '?page=3&sort=DateAdded&jobTitle=Software+Engineer&posted=1';
const [, html] = PAGES.jobs;
const EMPTY = [200, html.replace(/("initialJobOpenings": )\[.*\](?=\}\})/s, '$1[]')];
let view = PAGES.jobs;
let chrome = null;
const browser = await startBrowserTest(() => view, 1, { scraper: 'extension', enabled: 'FALSE' });
after(async () => {
  await chrome?.close();
  browser.close();
});
const show = url => chrome.evaluate(`chrome.tabs.create({ url: '${url}' }).then(() => {})`);
const loaded = part =>
  chrome.until(`page ${part}`, () => chrome.evaluate(`chrome.tabs.query({ active: true, currentWindow: true })
    .then(([t]) => t.status === 'complete' && t.url.includes('${part}'))`));
const notice = text =>
  chrome.until(text, () => chrome.evaluate(`document.querySelector('[data-site=remoterocketship]').textContent.includes('${text}')`));
const recorded = async () => (JSON.parse(browser.sheet.Scrapers[2][1]).source.url ?? '');
const runs = n => chrome.until(`${n} runs`, async () => (await chrome.run())?.history.length === n);

test('a recorded search is what every later run opens', { timeout: 120_000 }, async () => {
  chrome = await browser.launch();
  await chrome.setUp();
  await chrome.click('record');
  await notice('Open your Remote Rocketship search');

  view = PAGES.check;
  await show(`https://www.remoterocketship.com/remote-jobs/${SEARCH}`);
  await loaded('posted=1');
  await chrome.click('record');
  await notice('bot check');
  assert.equal(await recorded(), '', 'a check page is not recorded');

  view = PAGES.jobs;
  await chrome.reloadSite();
  await chrome.until('recorded', async () => {
    await chrome.click('record');
    return (await recorded()) !== '';
  });
  const expected = SEARCH.replace('page=3', 'page=1');
  assert.equal(new URL(await recorded()).search, expected, 'starts at page 1');

  await chrome.click('start');
  await runs(1);
  assert.equal(browser.addresses.at(-1), expected);
  assert.match((await chrome.run()).message, /Saved 1 to the/, 'saved without a click or the switch');
  await chrome.until('background page closed', async () => (await chrome.siteTabs()).length === 1);

  await chrome.click('open');
  await runs(2);
  assert.equal(browser.addresses.at(-1), expected);
  assert.equal((await chrome.run()).jobs.length, 3, 'Open page also reads the jobs');
  assert.equal((await chrome.siteTabs()).length, 2, 'and stays open in front of you');

  view = EMPTY;
  await chrome.click('start');
  await runs(3);
  assert.equal((await chrome.run()).state, 'done', 'no jobs in the last 24 hours is not a problem');
  assert.match((await chrome.run()).message, /no jobs for this search/);
});

test('two searches are read one after the other in one run', { timeout: 120_000 }, async () => {
  view = PAGES.jobs;
  const second = SEARCH.replace('page=3', 'page=1').replace('Software', 'Backend');
  await show(`https://www.remoterocketship.com/remote-jobs/${second}`);
  await loaded('Backend');
  await chrome.until('two recorded', async () => {
    await chrome.click('record');
    return Array.isArray(await recorded());
  });
  const urls = await recorded();
  assert.deepEqual(urls.map(u => new URL(u).searchParams.get('jobTitle')), ['Software Engineer', 'Backend Engineer']);

  const before = browser.addresses.length;
  await chrome.click('start');
  await runs(4);
  assert.deepEqual(browser.addresses.slice(before), urls.map(u => new URL(u).search));
  const run = await chrome.run();
  assert.equal(run.state, 'done', run.message);
  assert.match(run.message, /^2 pages, 3 jobs/, 'a job found by both is listed once');

  await chrome.click('remove');
  await chrome.until('one left', async () => (await recorded()) === urls[1]);
});

test('every site has a card with its own recorded search', () =>
  chrome.until('card', () => chrome.evaluate(
    "document.querySelectorAll('[data-site=echojobs] [data-action=record]').length === 1")));
