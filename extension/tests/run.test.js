import assert from 'node:assert/strict';
import { after, test } from 'node:test';

import { PAGES, sleep, startBrowserTest } from './browser.js';

let page = 'check';
let chrome = null;
const browser = await startBrowserTest(() => PAGES[page], 1);
after(async () => {
  await chrome?.close();
  browser.close();
});

test('a bot check waits for you, survives a restart and resumes', { timeout: 120_000 }, async () => {
  chrome = await browser.launch();
  await chrome.setUp();
  await chrome.click('start');
  await chrome.untilState('check');
  await chrome.until('red badge', async () => (await chrome.badge()) === '1');
  const expanded = value =>
    chrome.until(`card open: ${value}`, () =>
      chrome.evaluate(`document.querySelector('[data-site=remoterocketship] [aria-expanded]').getAttribute('aria-expanded') === '${value}'`));
  await expanded(true);
  await sleep(3000);
  assert.equal(browser.loads.length, 1, 'the page is left alone while it waits');

  await chrome.stopWorker(); // Chrome does this itself after 30 idle seconds
  await chrome.click('resume');
  await chrome.until('still a check', async () => /^Still/.test((await chrome.run()).message));
  assert.equal(browser.loads.length, 1, 'Resume looks at the page without reloading it');

  await chrome.close();
  chrome = await browser.launch();
  await chrome.until('badge after restart', async () => (await chrome.badge()) === '1');
  assert.equal((await chrome.run()).state, 'check');

  await chrome.until('panel', () => chrome.evaluate("Boolean(document.querySelector('[data-action=open]'))"));
  await chrome.click('open');
  await chrome.until('page open', async () => (await chrome.siteTabs()).length === 1);
  page = 'jobs';
  await chrome.reloadSite(); // stands in for you passing the check
  assert.ok(browser.scopes.every(s => s === 'spreadsheets.readonly'), 'read-only until there is something to save');
  browser.faults.append = true;
  await chrome.click('resume');
  await chrome.untilState('problem');
  const failed = await chrome.run();
  assert.match(failed.message, /^Not saved/);
  await expanded(true);
  await chrome.click('fold');
  await expanded(false);
  assert.deepEqual(failed.jobs.map(j => j.decision.state), ['new', 'saved', 'filtered']);
  assert.equal(failed.history[0].check, 'you');
  await chrome.until('badge cleared', async () => (await chrome.badge()) === '');

  browser.faults.append = false;
  const visits = browser.loads.length;
  await chrome.click('save');
  await chrome.untilState('done');
  assert.match((await chrome.run()).message, /^Saved 1 new/);
  await expanded(false);
  assert.equal(browser.loads.length, visits, 'saving again does not open the site');
  assert.equal(await chrome.evaluate("document.querySelectorAll('[data-action=save]').length"), 0);
  const [, ...tabs] = Object.keys(browser.sheet);
  const rows = browser.sheet[tabs.at(-1)];
  assert.match(tabs.at(-1), /^\d{4}-\d\d-\d\d$/);
  assert.deepEqual(rows.slice(1).map(r => r[0]), ["'rr-21021477"], 'one row');

  const before = browser.signIns();
  await chrome.click('start');
  await chrome.until('second run', async () => (await chrome.run()).history.length === 2);
  assert.equal(browser.signIns() - before, 1, 'a run reads the sheets once');
  assert.equal((await chrome.run()).history[0].check, 'none');
  assert.deepEqual((await chrome.run()).jobs.map(j => j.decision.state), ['saved', 'saved', 'filtered']);

  page = 'blocked';
  await chrome.click('start');
  await chrome.untilState('problem');
  assert.match((await chrome.run()).history[0].message, /refused/);
  await expanded(true); // a new problem opens a card you had closed
});
