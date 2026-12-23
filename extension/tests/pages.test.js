import assert from 'node:assert/strict';
import { after, test } from 'node:test';

import { PAGES, sleep, startBrowserTest } from './browser.js';

const [, html] = PAGES.jobs;
const EMPTY = [200, html.replace(/("initialJobOpenings": )\[.*\](?=\}\})/s, '$1[]')];
const jobsOn = n => [200, html.replaceAll('"id": 2102147', `"id": ${n + 1}102147`)];
let second = PAGES.check;
let chrome = null;
const browser = await startBrowserTest(n => ({ 1: jobsOn(1), 2: second })[n] ?? EMPTY, 5);
after(async () => {
  await chrome?.close();
  browser.close();
});

test('reads page after page, resumes on the page with the check, stops at the end', { timeout: 120_000 }, async () => {
  assert.notEqual(EMPTY[1], html);
  chrome = await browser.launch();
  await chrome.setUp();
  await chrome.click('start');
  await chrome.until('check on page 2', async () => (await chrome.run()).state === 'check', 35_000);
  assert.match((await chrome.run()).message, /page 2/);
  assert.equal((await chrome.run()).jobs.length, 3, 'page 1 is kept');

  second = jobsOn(2);
  await chrome.reloadSite(); // stands in for you passing the check
  await sleep(500);
  await chrome.click('resume');
  await chrome.untilState('done');
  const done = await chrome.run();
  assert.equal(done.jobs.length, 6);
  assert.match(done.message, /^2 pages, 6 jobs/);
  assert.deepEqual(browser.loads, [1, 2, 2, 3], 'page 1 is not read again; page 3 is empty, so no page 4');

  second = PAGES.blocked;
  await chrome.click('start');
  await chrome.untilState('problem');
  const blocked = await chrome.run();
  assert.match(blocked.message, /^Page 2: .*refused.*1 page, 3 jobs/);
  assert.ok(blocked.jobs.every(j => j.decision), 'page 1 still counts');
});
