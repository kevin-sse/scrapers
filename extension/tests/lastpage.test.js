import assert from 'node:assert/strict';
import { after, test } from 'node:test';

import { PAGES, startBrowserTest } from './browser.js';

const [status, check] = PAGES.check;
let second = [status, check, { hang: true }];
let chrome = null;
const browser = await startBrowserTest(n => (n === 2 ? second : PAGES.jobs), 5);
after(async () => {
  await chrome?.close();
  browser.close();
});

test('a check that never finishes loading still asks for you, and a missing page 2 ends the run', { timeout: 120_000 }, async () => {
  chrome = await browser.launch();
  await chrome.setUp();
  await chrome.click('start');
  await chrome.until('check on page 2', async () => (await chrome.run()).state === 'check', 45_000);
  assert.match((await chrome.run()).message, /page 2/);

  second = [302, '', { location: '/remote-jobs/?page=1' }];
  await chrome.reloadSite();
  await chrome.click('resume');
  await chrome.untilState('done');
  assert.match((await chrome.run()).message, /^1 page, 3 jobs/);
});
