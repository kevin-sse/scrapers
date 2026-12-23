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
  await sleep(500);
  await chrome.click('resume');
  await chrome.untilState('done');
  const done = await chrome.run();
  assert.deepEqual(done.jobs.map(j => j.decision.state), ['new', 'saved', 'filtered']);
  assert.equal(done.history[0].check, 'you');
  await chrome.until('badge cleared', async () => (await chrome.badge()) === '');

  const before = browser.signIns();
  await chrome.click('start');
  await chrome.until('second run', async () => (await chrome.run()).history.length === 2);
  assert.equal(browser.signIns() - before, 1, 'a run reads the sheets once');
  assert.equal((await chrome.run()).history[0].check, 'none');

  page = 'blocked';
  await chrome.click('start');
  await chrome.untilState('problem');
  assert.match((await chrome.run()).history[0].message, /refused/);
});
