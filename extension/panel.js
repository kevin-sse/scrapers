import { classify, collectFacts, collectStructure } from './analyze.js';
import { readSite, sheetId } from './control.js';
import { connect, importKey } from './google.js';
import { collectPage, decideAll, readSheets, runInPage, summarize } from './reader.js';
import { getRun } from './runs.js';
import { getSearch, saveSearch } from './searches.js';
import { clearSettings, loadSettings, saveSettings } from './settings.js';
import { SITES, STUDIED } from './sites.js';
import { isCompanyForm } from './urls.js';

const PAGE_LABELS = {
  jobs: 'Jobs page',
  check: 'Bot check',
  blocked: 'Blocked',
  unknown: 'Unknown page',
  error: 'Could not read the page',
};
const RUN_LABELS = {
  idle: 'Not run yet',
  reading: 'Reading',
  check: 'Needs you',
  problem: 'Problem',
  done: 'Done',
};
const BUTTONS = {
  idle: [['start', 'Run now'], ['open', 'Open page']],
  reading: [['open', 'Show page'], ['stop', 'Stop']],
  check: [['open', 'Open page'], ['resume', 'Resume'], ['stop', 'Stop']],
  problem: [['start', 'Run now'], ['open', 'Open page']],
  done: [['start', 'Run now'], ['open', 'Open page']],
};
const CHECK_LABELS = { none: '', auto: 'A bot check cleared by itself.', you: 'You passed a bot check.' };
const JOB_GROUPS = { new: 'New', saved: 'Already saved', filtered: 'Filtered out' };
const HISTORY_SHOWN = 10;
const el = id => document.getElementById(id);
let analyzedTab = null;

function make(tag, text, className = '') {
  const node = document.createElement(tag);
  node.textContent = text;
  node.className = className;
  return node;
}

function link(url, label = url) {
  const a = make('a', label);
  a.href = url;
  a.target = '_blank';
  a.rel = 'noreferrer';
  return a;
}

function line(...parts) {
  const div = document.createElement('div');
  div.append(...parts);
  return div;
}

function jobItem(job) {
  const li = document.createElement('li');
  if (job.decision) {
    const tag = make('span', job.decision.label, 'tag');
    tag.dataset.state = job.decision.state;
    li.append(line(tag));
  }
  const facts = [job.location, job.posted_at, job.salary].filter(Boolean).join(' · ');
  const own = isCompanyForm(job.job_url);
  li.append(
    line(make('strong', job.title)),
    line(link(job.company_url, job.company), ` · ${facts}`),
    line(own ? 'Company link: ' : 'No company link, only: ', link(job.job_url)),
  );
  return li;
}

const time = iso =>
  new Date(iso).toLocaleString(undefined, { dateStyle: 'medium', timeStyle: 'short' });

const opened = new Set(); // sections you opened, kept while the card is drawn again

function section(key, title, ...content) {
  const details = make('details', '');
  details.open = opened.has(key);
  details.addEventListener('toggle', () => (details.open ? opened.add(key) : opened.delete(key)));
  details.append(make('summary', title), ...content);
  return details;
}

function actionButton(site, action, label) {
  const button = make('button', label, ['start', 'save', 'resume'].includes(action) ? 'primary' : '');
  button.dataset.action = action;
  button.addEventListener('click', () => chrome.runtime.sendMessage({ action, site }));
  return button;
}

function siteSwitch(site, run) {
  const on = Boolean(run.schedule?.active);
  const button = make('button', '', 'switch');
  button.dataset.action = 'switch';
  button.setAttribute('role', 'switch');
  button.setAttribute('aria-checked', String(on));
  button.setAttribute('aria-label', `Run ${SITES[site].LABEL} by itself`);
  button.disabled = Boolean(run.switching) || !run.schedule;
  button.addEventListener('click', () => {
    button.disabled = true;
    chrome.runtime.sendMessage({ action: 'switch', site, on: !on });
  });
  return button;
}

function scheduleText(run) {
  if (run.switching) return 'Updating your sheet…';
  if (!run.schedule) return '';
  if (!run.schedule.active) return 'Off. Nothing runs by itself.';
  if (['reading', 'check'].includes(run.state)) return '';
  if (run.schedule.nextRunAt <= Date.now()) return 'Next run starts within a few minutes';
  return `Next run about ${time(run.schedule.nextRunAt)}`;
}

const notices = new Map(); // what the last click on Record or Copy report did, by site

async function activeTab() {
  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
  return tab;
}

// Chrome hides the address of any site the extension has no access to.
const isOn = (tab, { START_URL }) => Boolean(tab?.url) && new URL(tab.url).origin === new URL(START_URL).origin;

/** Keeps the address of the page in front of you; throws when it isn't a search. */
async function recordSearch(site) {
  const module = SITES[site] ?? STUDIED[site];
  const tab = await activeTab();
  if (!isOn(tab, module)) throw new Error(`Open your ${module.LABEL} search in this window first.`);
  const facts = await runInPage(tab.id, collectFacts);
  const { kind } = classify(facts);
  if (kind === 'check' || kind === 'blocked') throw new Error('This page is a bot check or a block, not a search.');
  if (!SITES[site]) return saveSearch(site, facts.url);
  if (!module.isSearch(facts.url) || (kind !== 'jobs' && facts.nextDataJobs !== 0)) {
    throw new Error('This page is not a job search. Open the list of jobs first.');
  }
  return saveSearch(site, module.pageUrl(facts.url, 1));
}

function noticeButton(site, action, label, work, success) {
  const button = make('button', label);
  button.dataset.action = action;
  button.addEventListener('click', async () => {
    try {
      await work();
      notices.set(site, { text: success });
    } catch (e) {
      notices.set(site, { text: `Nothing changed: ${e.message}`, error: true });
    }
    showSites();
  });
  return button;
}

const recordButton = site =>
  noticeButton(site, 'record', 'Record this search', () => recordSearch(site), SITES[site] ? 'Recorded. Every run now opens this search.' : 'Recorded. Open page now opens this search.');

function searchParts(site, search) {
  const { START_URL } = SITES[site] ?? STUDIED[site];
  const url = search?.url ?? START_URL;
  const title = search ? `Search recorded ${time(search.recordedAt)}` : 'Search: nothing recorded yet';
  const filters = [...new URL(url).searchParams].filter(([name]) => name !== 'page');
  const rows = filters.map(([name, value]) => line(make('b', `${name}: `), value.replaceAll(',', ', ')));
  const parts = [section(`${site}:search`, title, ...rows, line(link(url, 'Address')))];
  const notice = notices.get(site);
  if (notice) parts.unshift(make('div', notice.text, notice.error ? 'error' : 'muted'));
  return parts;
}

function studiedCard(site, search) {
  const card = make('section', '', 'card');
  const { LABEL, START_URL } = STUDIED[site];
  card.append(line(make('strong', LABEL), make('span', 'No reader yet', 'pill')));
  card.append(make('p', 'Jobs here can\'t be read yet. Open your search, record it, then copy the report.'));
  const open = make('button', 'Open page', 'primary');
  open.dataset.action = 'open';
  open.addEventListener('click', () => chrome.tabs.create({ url: search?.url ?? START_URL }));
  const report = noticeButton(site, 'report', 'Copy report', async () => {
    if (!isOn(await activeTab(), STUDIED[site])) throw new Error(`Open a ${LABEL} page in this window first.`);
    await analyze();
    if (!el('report').textContent) throw new Error(el('message').textContent);
    await navigator.clipboard.writeText(el('report').textContent);
  }, 'Report copied.');
  const row = line(open, recordButton(site), report);
  row.className = 'buttons';
  card.append(row, ...searchParts(site, search));
  card.dataset.site = site;
  return card;
}

function siteCard(site, run, search) {
  const card = make('section', '', 'card');
  card.dataset.site = site;
  card.dataset.state = run.state;
  const names = line(make('strong', SITES[site].LABEL), make('span', RUN_LABELS[run.state], 'pill'));
  const head = line(names, siteSwitch(site, run));
  head.className = 'head';
  card.append(head);
  const schedule = scheduleText(run);
  if (schedule) card.append(make('div', schedule, 'muted'));
  if (run.switchError) card.append(make('div', run.switchError, 'error'));

  const jobs = run.jobs ?? [];
  // Jobs this run saved still count as new to you.
  const groupOf = d => (d?.savedNow ? 'new' : d?.state);
  const group = state => jobs.filter(j => groupOf(j.decision) === state);
  const unsaved = jobs.filter(j => j.decision?.state === 'new').length;
  const decided = jobs.some(j => j.decision);
  if (run.state !== 'done' || !decided) card.append(make('p', run.message));
  if (decided) {
    const counts = make('div', '', 'counts');
    for (const [state, label] of Object.entries(JOB_GROUPS)) {
      const count = line(make('b', String(group(state).length)), make('span', label));
      count.dataset.state = state;
      counts.append(count);
    }
    card.append(counts);
  }

  const buttons = [...BUTTONS[run.state]];
  if (unsaved && ['done', 'problem'].includes(run.state)) {
    buttons.unshift(['save', `Save ${unsaved} new jobs`]);
  }
  const row = line(...buttons.map(([action, label]) => actionButton(site, action, label)), recordButton(site));
  row.className = 'buttons';
  card.append(row, ...searchParts(site, search));

  for (const [state, label] of Object.entries(JOB_GROUPS)) {
    const list = document.createElement('ol');
    list.append(...group(state).map(jobItem));
    if (list.childElementCount) {
      card.append(section(`${site}:${state}`, `${label} (${list.childElementCount})`, list));
    }
  }
  if (run.history.length) {
    const past = run.history.slice(0, HISTORY_SHOWN).map(h => {
      const entry = line(make('b', `${time(h.at)} · ${RUN_LABELS[h.result]}`));
      entry.append(line([CHECK_LABELS[h.check], h.message].filter(Boolean).join(' ')));
      entry.className = 'past';
      return entry;
    });
    card.append(section(`${site}:history`, 'History', ...past));
  }
  return card;
}

async function showSites() {
  const names = Object.keys(SITES);
  const studied = Object.keys(STUDIED);
  const runs = await Promise.all(names.map(getRun));
  const searches = await Promise.all([...names, ...studied].map(getSearch));
  el('sites').replaceChildren(
    ...names.map((site, i) => siteCard(site, runs[i], searches[i])),
    ...studied.map((site, i) => studiedCard(site, searches[names.length + i])),
  );
}

function show(kind, message, report = '') {
  el('result').hidden = false;
  el('result').dataset.kind = kind;
  el('kind').textContent = PAGE_LABELS[kind];
  el('message').textContent = message;
  el('more').hidden = !report;
  el('report').textContent = report;
  el('jobs').replaceChildren();
}

async function analyze() {
  const tab = await activeTab();
  const site = Object.keys(SITES).find(s => isOn(tab, SITES[s]));
  const studied = Object.values(STUDIED).some(s => isOn(tab, s));
  if (!site && !studied) {
    show('error', 'Open a Remote Rocketship or startup.jobs page first.');
    return;
  }
  try {
    const facts = await runInPage(tab.id, collectFacts);
    let { kind, message } = classify(facts);
    if (studied && kind === 'unknown') message = 'No reader for this site yet. Copy the report.';
    analyzedTab = tab.id;
    // Page text can hold account details, so only its length goes in the report.
    const { text, ...rest } = facts;
    if (studied) Object.assign(rest, await runInPage(tab.id, collectStructure));
    show(kind, message, JSON.stringify({ kind, ...rest, textLength: text.length }, null, 2));
    if (site && facts.nextDataJobs > 0) await showPageJobs(site, tab.id);
  } catch (e) {
    show('error', e.message);
  }
}

async function showPageJobs(site, tabId) {
  const jobs = await collectPage(site, tabId);
  el('jobs').replaceChildren(...jobs.map(jobItem));
  el('message').textContent = `${summarize(jobs)} Reading your sheets…`;
  try {
    const decided = await decideAll(jobs, readSheets(site));
    el('jobs').replaceChildren(...decided.map(jobItem));
    el('message').textContent = summarize(decided);
  } catch (e) {
    el('message').textContent = `${summarize(jobs)} Not checked against your sheets: ${e.message}`;
  }
}

async function save() {
  try {
    const html = await runInPage(analyzedTab, () => document.documentElement.outerHTML);
    const file = document.createElement('a');
    file.href = URL.createObjectURL(new Blob([html], { type: 'text/html' }));
    file.download = `page-${el('result').dataset.kind}.html`;
    file.click();
    URL.revokeObjectURL(file.href);
  } catch (e) {
    show('error', e.message);
  }
}

async function connectSheets() {
  const say = message => (el('settings-message').textContent = message);
  say('Testing…');
  try {
    const old = await loadSettings();
    const account = el('key').value.trim() ? await importKey(el('key').value) : old?.account;
    const jobsSheetId = sheetId(el('jobs-sheet').value);
    if (!account || !jobsSheetId) {
      say('Fill in both fields.');
      return;
    }
    await readSite(await connect(account), jobsSheetId, Object.keys(SITES)[0]);
    await saveSettings({ account, jobsSheetId });
    el('key').value = '';
    say('Connected. The key is saved for signing only; its text is not kept.');
    chrome.runtime.sendMessage({ action: 'tick' });
  } catch (e) {
    say(e.message);
  }
}

async function forget() {
  await clearSettings();
  el('key').value = '';
  el('settings-message').textContent = 'Key removed.';
}

async function showSettings() {
  const settings = await loadSettings();
  el('settings').open = !settings;
  el('jobs-sheet').value = settings?.jobsSheetId ?? '';
  if (settings) el('key').placeholder = 'Saved. Paste a new key to replace it.';
}

showSettings();
showSites();
for (const site of Object.keys(SITES)) chrome.runtime.sendMessage({ action: 'refresh', site });
// Any message starts the worker, which then corrects the badge and interrupted runs.
chrome.runtime.sendMessage({ action: 'wake' });
chrome.storage.local.onChanged.addListener(showSites);
el('connect').addEventListener('click', connectSheets);
el('forget').addEventListener('click', forget);
el('analyze').addEventListener('click', analyze);
el('save').addEventListener('click', save);
el('copy').addEventListener('click', () => navigator.clipboard.writeText(el('report').textContent));
