import { classify, collectFacts } from './analyze.js';
import { readSite, sheetId } from './control.js';
import { connect, importKey } from './google.js';
import { collectPage, decideAll, readSheets, runInPage, summarize } from './reader.js';
import { getRun } from './runs.js';
import { clearSettings, loadSettings, saveSettings } from './settings.js';
import { SITES } from './sites.js';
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
  idle: [['start', 'Run now']],
  reading: [['stop', 'Stop']],
  check: [['open', 'Open page'], ['resume', 'Resume'], ['stop', 'Stop']],
  problem: [['start', 'Try again']],
  done: [['start', 'Run now']],
};
const CHECK_LABELS = { none: 'no bot check', auto: 'check cleared by itself', you: 'you passed a check' };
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

function siteCard(site, run) {
  const card = make('section', '', 'card');
  card.dataset.state = run.state;
  const heading = line(make('strong', SITES[site].LABEL), ` · ${RUN_LABELS[run.state]}`);
  card.append(heading, line(run.message));
  if (run.schedule?.active && !['reading', 'check'].includes(run.state)) {
    const at = Math.max(run.schedule.nextRunAt, Date.now());
    card.append(line(`Next run ${time(at)}, while Chrome is open.`));
    if (run.testRuns) card.append(line(`Testing: ${run.testRuns} quick runs left.`));
  } else if (run.schedule && !run.schedule.active) {
    card.append(line('Automatic runs are off in the Scrapers tab.'));
  }
  const buttons = [...BUTTONS[run.state]];
  const unsaved = run.jobs?.filter(j => j.decision?.state === 'new').length;
  if (unsaved && ['done', 'problem'].includes(run.state)) {
    buttons.unshift(['save', `Save ${unsaved} new jobs`]);
  }
  if (run.schedule?.active && ['done', 'problem'].includes(run.state)) {
    buttons.push(run.testRuns ? ['reset', 'Reset timer'] : ['test', 'Test timer (5 min)']);
  }
  for (const [action, label] of buttons) {
    const button = make('button', label);
    button.dataset.action = action;
    button.addEventListener('click', () => chrome.runtime.sendMessage({ action, site }));
    card.append(button);
  }
  if (run.history.length) {
    const past = make('details', '');
    past.append(make('summary', `Last run ${time(run.history[0].at)}`));
    for (const h of run.history.slice(0, HISTORY_SHOWN)) {
      past.append(line(`${time(h.at)}: ${RUN_LABELS[h.result]}, ${CHECK_LABELS[h.check]}. ${h.message ?? ''}`));
    }
    card.append(past);
  }
  if (run.jobs?.length) {
    const jobs = make('details', '');
    jobs.append(make('summary', `Jobs from this run (${run.jobs.length})`));
    const list = document.createElement('ol');
    list.append(...run.jobs.map(jobItem));
    jobs.append(list);
    card.append(jobs);
  }
  return card;
}

async function showSites() {
  const names = Object.keys(SITES);
  const runs = await Promise.all(names.map(getRun));
  el('sites').replaceChildren(...names.map((site, i) => siteCard(site, runs[i])));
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
  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
  // Chrome hides the URL of any site the extension has no access to.
  const site = tab?.url && Object.keys(SITES).find(s => tab.url.startsWith(new URL(SITES[s].START_URL).origin));
  if (!site) {
    show('error', 'Open a Remote Rocketship page first; other sites are not set up yet.');
    return;
  }
  try {
    const facts = await runInPage(tab.id, collectFacts);
    const { kind, message } = classify(facts);
    analyzedTab = tab.id;
    // Page text can hold account details, so only its length goes in the report.
    const { text, ...rest } = facts;
    show(kind, message, JSON.stringify({ kind, ...rest, textLength: text.length }, null, 2));
    if (facts.nextDataJobs > 0) await showPageJobs(site, tab.id);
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
// Any message starts the worker, which then corrects the badge and interrupted runs.
chrome.runtime.sendMessage({ action: 'wake' });
chrome.storage.local.onChanged.addListener(showSites);
el('connect').addEventListener('click', connectSheets);
el('forget').addEventListener('click', forget);
el('analyze').addEventListener('click', analyze);
el('save').addEventListener('click', save);
el('copy').addEventListener('click', () => navigator.clipboard.writeText(el('report').textContent));
