import assert from 'node:assert/strict';
import { after, test } from 'node:test';

import * as echojobs from '../echojobs.js';
import { SITES, STUDIED } from '../sites.js';
import { PAGES, startBrowserTest } from './browser.js';

const row = { scraper: 'extension', enabled: 'FALSE', interval_hours: '3', status: '', last_run_at: '', next_run_at: '', last_error: '' };
let chrome = null;
const browser = await startBrowserTest(() => PAGES.jobs, 1, row);
after(async () => {
  await chrome?.close();
  browser.close();
});
const sheetRow = site => {
  const [header, ...rows] = browser.sheet.Scrapers;
  const values = rows.find(r => r[0] === site);
  return values && Object.fromEntries(header.map((name, i) => [name, values[i]]));
};

test('an EchoJobs row becomes a job that points at its EchoJobs page', () => {
  const item = {
    path: '/job/acme-software-engineer-1nrnk', title: 'Software Engineer', company: 'Acme', domain: 'acme.com',
    salary: '$110k–$150k', facts: ['Remote · US-eligible', 'Mid Level'], added: '18h ago',
    remoteType: 'fully_remote', readAt: Date.parse('2026-12-26T11:18:00Z'),
  };
  const { description, ...job } = echojobs.parseJob(item);
  assert.deepEqual(job, {
    job_id: 'echo-acme-software-engineer-1nrnk', title: 'Software Engineer',
    job_url: 'https://echojobs.io/job/acme-software-engineer-1nrnk',
    apply_links: ['https://echojobs.io/job/acme-software-engineer-1nrnk'],
    company: 'Acme', company_url: 'https://acme.com/', location: 'Remote · US-eligible', work_mode: 'remote',
    posted_at: '2026-12-25', salary: '$110k–$150k', place: { mode: 'remote', countries: ['US'], worldwide: false },
  });
  const state = echojobs.parseJob({ ...item, facts: ['California, United States', 'Senior'] });
  assert.deepEqual([state.location, state.work_mode], ['California, United States', 'remote']);
  assert.equal(echojobs.parseJob({ ...item, added: '3 days ago' }).posted_at, '2026-12-23');
  assert.equal(echojobs.parseJob({ ...item, added: 'recently' }).posted_at, '');
  assert.equal(echojobs.parseJob({ ...item, title: undefined }), null);
  assert.ok(echojobs.isSearch(echojobs.START_URL));
  assert.ok(!echojobs.isSearch('https://echojobs.io/job/acme-software-engineer-1nrnk'));
});

test('Chrome may open every listed site', async () => {
  const { default: manifest } = await import('../manifest.json', { with: { type: 'json' } });
  for (const { START_URL } of [...Object.values(SITES), ...Object.values(STUDIED)]) {
    assert.ok(manifest.host_permissions.includes(`${new URL(START_URL).origin}/*`), START_URL);
  }
});

test('a new site gets its own row, turned off, when you first run it', { timeout: 120_000 }, async () => {
  chrome = await browser.launch();
  await chrome.setUp();
  await chrome.until('row is missing', () =>
    chrome.evaluate("chrome.storage.local.get().then(s => s['run:echojobs'].schedule.missing)"));
  assert.equal(sheetRow('echojobs'), undefined, 'opening the panel adds nothing');
  const saves = await chrome.evaluate("document.querySelector('[data-site=echojobs] .body').textContent");
  assert.match(saves, /Jobs to save: 2 titles, remote, last 36500 days/, 'shows the default criteria');

  await chrome.click('start', 'echojobs');
  await chrome.until('done', () => chrome.evaluate("chrome.storage.local.get().then(s => s['run:echojobs'].state === 'done')"));
  const added = sheetRow('echojobs');
  assert.equal(added.enabled, 'FALSE', 'one run by hand does not switch it on');
  assert.equal(added.interval_hours, '12');
  assert.equal(added.sheet, sheetRow('remoterocketship').sheet);
  const jobs = await chrome.evaluate("chrome.storage.local.get().then(s => s['run:echojobs'].jobs.map(j => [j.company, j.title, j.company_url, j.decision.savedNow ?? false]))");
  assert.deepEqual(jobs, [
    ['Faro Health', 'Senior Software Engineer', 'https://faro.ai/', true],
    ['Checkmate', 'Software Engineer (Full Stack)', 'https://joincheckmate.com/', true],
    ['AGent Energy', 'Software Engineer, Platform', '', true],
    ['AGent Energy', 'Software Engineer, EM Ops', '', false], // "ops" is left out in the test's criteria
    ['Intermountain Health', 'Software Engineer', 'https://intermountainhealth.org/', true],
  ]);

  await chrome.click('switch', 'echojobs');
  await chrome.until('turned on', async () => sheetRow('echojobs').enabled === 'TRUE');
  assert.equal(browser.sheet.Scrapers.filter(r => r[0] === 'echojobs').length, 1);
  assert.equal(sheetRow('remoterocketship').enabled, 'FALSE', 'other rows stay as they are');
});

test('Refresh shows an edit made in the sheet a moment ago', { timeout: 60_000 }, async () => {
  const [header] = browser.sheet.Scrapers;
  const cells = { site: 'jobgether', scraper: 'scrapers', enabled: 'FALSE', status: 'disabled' };
  const added = header.map(name => cells[name] ?? '');
  browser.sheet.Scrapers.push(added);
  const pill = () => chrome.evaluate("[...document.querySelectorAll('.other')].find(o => o.textContent.startsWith('jobgether'))?.querySelector('.pill').textContent");
  const refresh = () => chrome.evaluate("document.querySelector('#refresh').click()");
  await refresh();
  await chrome.until('off', async () => (await pill()) === 'off');

  added[header.indexOf('enabled')] = 'TRUE';
  await chrome.until('button is back', () => chrome.evaluate("!document.querySelector('#refresh').disabled"));
  await refresh();
  await chrome.until('on', async () => (await pill()) === 'on, waiting for its next run');
  assert.match(await chrome.evaluate("document.querySelector('#synced').textContent"), /^Sheet read /);
  assert.equal(await chrome.evaluate("document.querySelector('#sync-error').textContent"), '');
});
