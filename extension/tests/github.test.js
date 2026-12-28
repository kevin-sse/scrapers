// Sites read on GitHub, changed from the panel.
import assert from 'node:assert/strict';
import { after, test } from 'node:test';

import { PAGES, startBrowserTest } from './browser.js';

const row = { scraper: 'extension', enabled: 'FALSE', interval_hours: '3', status: 'disabled', last_run_at: '', next_run_at: '', last_error: '', searches: '' };
const browser = await startBrowserTest(() => PAGES.jobs, 1, row);
const LAST = '2026-12-27T10:00:00-06:00';
const SHEET = browser.sheet.Scrapers[2][2];
const add = (site, scraper, criteria, searches = '') =>
  browser.sheet.Scrapers.push([site, criteria, SHEET, scraper, 'TRUE', '6', 'ok', LAST, '', '', searches]);
add('jobright', 'scrapers', '');
add('himalayas', 'scrapers', '{"source": {"max_pages": 15}}', 'full stack: 20 found, 14 fit, usual 12.5 · software engineer: 9 found, 0 fit, usual 6.0');
add('elsewhere', 'other', '');
let chrome = null;
after(async () => {
  await chrome?.close();
  browser.close();
});
const cell = (site, name) => browser.sheet.Scrapers.find(r => r[0] === site)[browser.sheet.Scrapers[0].indexOf(name)];
const text = site => chrome.evaluate(`document.querySelector('[data-site=${site}]').textContent`);
const shows = (site, part) => chrome.until(part, async () => (await text(site)).includes(part));
const type = (site, name, value) =>
  chrome.until(`${name} titles`, () => chrome.evaluate(`(t => { t.focus(); t.value = ${JSON.stringify(value)}; t.setSelectionRange(3, 3); t.dispatchEvent(new Event('input')); return true; })(document.querySelector('[data-site=${site}] [data-action=titles-${name}]'))`));
const record = async (title, count) => {
  await chrome.evaluate(`chrome.tabs.create({ url: 'https://jobright.ai/remote-jobs?jobTitle=${title}' }).then(() => {})`);
  await chrome.until(`${title} recorded`, async () => {
    await chrome.click('record', 'jobright');
    return [JSON.parse(cell('jobright', 'criteria') || '{}').source?.url ?? []].flat().length === count;
  });
};

test('switch, interval and searches of a GitHub site go to its row', { timeout: 120_000 }, async () => {
  chrome = await browser.launch();
  await chrome.setUp();
  await shows('jobright', 'On, on GitHub');
  await chrome.click('switch', 'jobright');
  await chrome.until('off', async () => cell('jobright', 'enabled') === 'FALSE');
  await shows('jobright', 'Turned off in your sheet');
  assert.equal(cell('himalayas', 'enabled'), 'TRUE', 'other rows stay as they are');

  await chrome.evaluate("(m => { m.value = '24'; m.dispatchEvent(new Event('change')); })(document.querySelector('[data-site=jobright] [data-action=interval]'))");
  await chrome.until('24 hours', async () => cell('jobright', 'interval_hours') === '24');
  assert.equal(Date.parse(cell('jobright', 'next_run_at').slice(1)) - Date.parse(LAST), 24 * 3_600_000);

  await record('software+engineer', 1);
  await record('full+stack', 2);
  await shows('jobright', 'Your searches (2');
  await chrome.click('remove', 'jobright');
  await shows('jobright', 'Your searches (1');
  assert.equal(JSON.parse(cell('jobright', 'criteria')).source.url, 'https://jobright.ai/remote-jobs?jobTitle=full+stack');
  assert.equal(await chrome.evaluate("document.querySelectorAll('[data-site=elsewhere] [data-action=switch]').length"), 0, 'rows of other scrapers are only shown');
});

test('titles are edited for one site and for every site', { timeout: 60_000 }, async () => {
  await shows('himalayas', 'full stack 20 found, 14 fit');
  // Open the list, the card and its sections, as you would to type there.
  await chrome.click('fold', 'himalayas');
  await chrome.evaluate("document.querySelectorAll('#github, [data-site=himalayas] details').forEach(d => (d.open = true))");
  await chrome.click('edit-titles', 'himalayas');
  await type('himalayas', 'include', 'data engineer\nfull stack');
  await chrome.evaluate("chrome.storage.local.set({ redraw: Date.now() })");
  await new Promise(resolve => setTimeout(resolve, 500));
  assert.deepEqual(await chrome.evaluate('[document.activeElement.value, document.activeElement.selectionStart]'), ['data engineer\nfull stack', 3], 'drawing the cards again keeps what you typed');
  await chrome.click('save-titles', 'himalayas');
  await shows('himalayas', 'This site has its own titles');
  assert.deepEqual(JSON.parse(cell('himalayas', 'criteria')), { source: { max_pages: 15 }, title_include: ['data engineer', 'full stack'] });

  await chrome.click('edit-titles', '_default');
  await type('_default', 'include', '');
  await chrome.click('save-titles', '_default');
  await shows('_default', 'Keep at least one title');
  await type('_default', 'include', 'platform engineer');
  await chrome.click('save-titles', '_default');
  await shows('_default', 'Titles saved for every site');
  const all = JSON.parse(cell('_default', 'criteria'));
  assert.deepEqual([all.title_include, all.title_exclude, all.max_age_days], [['platform engineer'], ['ops'], 36500]);

  await chrome.click('default-titles', 'himalayas');
  await chrome.until('default again', async () => !cell('himalayas', 'criteria').includes('title'));
});
