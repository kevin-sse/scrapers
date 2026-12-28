import assert from 'node:assert/strict';
import { after, test } from 'node:test';

import { BOARDS, parseJob } from '../getro.js';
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

test('a Getro job becomes a row that never points at the board itself', () => {
  const item = {
    id: 5, title: 'Senior Software Engineer ', url: 'https://boards.greenhouse.io/acme/jobs/1?utm_source=getro',
    createdAt: 1798032686, workMode: 'on_site', locations: ['Denver, CO, USA'], searchableLocations: ['United States'],
    company: 'Acme', pay: { min: 140000, max: 250000, currencyCode: 'USD', salaryType: 'per year' },
  };
  const { description, ...job } = parseJob(item);
  assert.deepEqual(job, {
    job_id: 'getro-5', title: 'Senior Software Engineer', job_url: 'https://boards.greenhouse.io/acme/jobs/1',
    apply_links: ['https://boards.greenhouse.io/acme/jobs/1'], company: 'Acme', company_url: '',
    location: 'Denver, CO, USA', work_mode: 'onsite', posted_at: '2026-12-23',
    salary: '140k–250k USD per year', place: { mode: null, countries: ['US'], worldwide: false },
  });
  assert.equal(parseJob({ ...item, url: null }), null);
  assert.equal(parseJob({ ...item, pay: null }).salary, '');
  assert.ok(BOARDS[0].isSearch('https://jobs.accel.com/jobs?q=x'));
  assert.ok(!BOARDS[0].isSearch('https://jobs.accel.com/companies/acme/jobs/5-dev'));
});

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
    chrome.evaluate("chrome.storage.local.get().then(s => s['run:purposejobs'].schedule.missing)"));
  assert.equal(sheetRow('purposejobs'), undefined, 'opening the panel adds nothing');

  const saves = site => chrome.evaluate(`document.querySelector('[data-site=${site}] .body').textContent`);
  for (const site of ['purposejobs', 'echojobs']) {
    assert.match(await saves(site), /Jobs to save: 2 titles, remote, last 36500 days/, `${site} shows the default criteria`);
  }

  await chrome.click('start', 'purposejobs');
  await chrome.until('done', () => chrome.evaluate("chrome.storage.local.get().then(s => s['run:purposejobs'].state === 'done')"));
  const added = sheetRow('purposejobs');
  assert.equal(added.enabled, 'FALSE');
  assert.equal(added.interval_hours, '12');
  assert.equal(added.sheet, sheetRow('remoterocketship').sheet);
  const jobs = await chrome.evaluate("chrome.storage.local.get().then(s => s['run:purposejobs'].jobs.map(j => [j.title, j.decision.savedNow ?? false]))");
  assert.equal(jobs.length, 6);
  assert.deepEqual(jobs.filter(j => j[1]).map(j => j[0]), [
    'Senior Software Engineer',
    'Staff Product Manager & Software Engineer, Infrastructure Efficiency',
  ]);

  await chrome.click('switch', 'purposejobs');
  await chrome.until('turned on', async () => sheetRow('purposejobs').enabled === 'TRUE');
  assert.equal(browser.sheet.Scrapers.filter(r => r[0] === 'purposejobs').length, 1);
  assert.equal(sheetRow('remoterocketship').enabled, 'FALSE', 'other rows stay as they are');
});

test('filters clicked on a Getro board are recorded and opened by the next run', { timeout: 60_000 }, async () => {
  // Getro packs clicked filters into one value and changes the address without loading the page again.
  const packed = btoa(JSON.stringify({ job_functions: ['Software Engineering'], searchable_locations: ['United States'] }));
  const url = `https://www.purpose.jobs/discover/jobs?filter=${packed}`;
  await chrome.evaluate("chrome.tabs.create({ url: 'https://www.purpose.jobs/discover/jobs' }).then(() => {})");
  const tab = "chrome.tabs.query({ active: true, currentWindow: true }).then(([t]) => t)";
  await chrome.until('board', () => chrome.evaluate(`${tab}.then(t => t.status === 'complete' && t.url.includes('purpose.jobs'))`));
  await chrome.evaluate(`${tab}.then(t => chrome.scripting.executeScript({
    target: { tabId: t.id }, args: ['${url}'], func: to => history.pushState({}, '', to) })).then(() => {})`);
  const stored = key => chrome.evaluate(`chrome.storage.local.get().then(s => s['${key}:purposejobs'])`);
  await chrome.click('record', 'purposejobs');
  await chrome.until('recorded', async () => (await stored('search'))?.url === url);
  await chrome.until('filters shown', () => chrome.evaluate(
    "document.querySelector('[data-site=purposejobs] .body').textContent.includes('United States')"));

  const before = (await stored('run')).history.length;
  await chrome.click('open', 'purposejobs');
  await chrome.until('done', async () => (await stored('run')).history.length > before);
  assert.equal((await stored('run')).url, url);
  assert.equal(await chrome.evaluate(`${tab}.then(t => t.url)`), url, 'the page you see has your filters');
});

test('EchoJobs is read and saved from its list', { timeout: 60_000 }, async () => {
  await chrome.click('start', 'echojobs');
  await chrome.until('done', () => chrome.evaluate("chrome.storage.local.get().then(s => s['run:echojobs'].state === 'done')"));
  const jobs = await chrome.evaluate("chrome.storage.local.get().then(s => s['run:echojobs'].jobs.map(j => [j.company, j.title, j.company_url, j.decision.savedNow ?? false]))");
  assert.deepEqual(jobs, [
    ['Faro Health', 'Senior Software Engineer', 'https://faro.ai/', true],
    ['Checkmate', 'Software Engineer (Full Stack)', 'https://joincheckmate.com/', true],
    ['AGent Energy', 'Software Engineer, Platform', '', true],
    ['AGent Energy', 'Software Engineer, EM Ops', '', false], // "ops" is left out in the test's criteria
    ['Intermountain Health', 'Software Engineer', 'https://intermountainhealth.org/', true],
  ]);
  assert.equal(sheetRow('echojobs').enabled, 'FALSE', 'one run by hand does not switch it on');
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
