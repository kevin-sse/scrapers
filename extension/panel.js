import { classify, collectFacts } from './analyze.js';
import { readSavedIds, readSite, sheetId } from './control.js';
import { judge, resolve } from './criteria.js';
import { connect, importKey } from './google.js';
import { OPTION_KEYS, SITE, centralDate, collectJobs, parseJob } from './rocketship.js';
import { clearSettings, loadSettings, saveSettings } from './settings.js';
import { isCompanyForm } from './urls.js';

const LABELS = {
  jobs: 'Jobs page',
  check: 'Bot check',
  blocked: 'Blocked',
  unknown: 'Unknown page',
  error: 'Could not read the page',
};
const el = id => document.getElementById(id);
let analyzedTab = null;

function show(kind, message, report = '') {
  el('result').hidden = false;
  el('result').dataset.kind = kind;
  el('kind').textContent = LABELS[kind];
  el('message').textContent = message;
  el('more').hidden = !report;
  el('report').textContent = report;
  el('jobs').replaceChildren();
}

function link(url, label = url) {
  const a = document.createElement('a');
  a.href = url;
  a.target = '_blank';
  a.rel = 'noreferrer';
  a.textContent = label;
  return a;
}

function line(...parts) {
  const div = document.createElement('div');
  div.append(...parts);
  return div;
}

/** What to do with a job: {state: new | saved | filtered, label}. */
function decide(job, rules, savedIds, today) {
  const { reason, flags } = judge(rules, job, today);
  if (reason) return { state: 'filtered', label: `Filtered out: ${reason}` };
  if (savedIds.has(job.job_id)) return { state: 'saved', label: 'Already saved' };
  return { state: 'new', label: flags.length ? `New (${flags.join(', ')})` : 'New' };
}

/** Rules and saved ids from the sheets, or null before setup. */
async function readSheets() {
  const settings = await loadSettings();
  if (!settings) return null;
  const sheets = await connect(settings.account);
  const site = await readSite(sheets, settings.jobsSheetId, SITE);
  const rules = resolve(site.defaultCriteria, site.criteria, OPTION_KEYS);
  return { rules, savedIds: await readSavedIds(sheets, site.sheet) };
}

async function showJobs(tabId) {
  const jobs = (await runInPage(tabId, collectJobs)).map(parseJob).filter(Boolean);
  const own = jobs.filter(j => isCompanyForm(j.job_url)).length;
  const summary = `${jobs.length} jobs, ${own} with a company link.`;
  el('jobs').replaceChildren(...jobs.map(job => jobItem(job)));
  el('message').textContent = `${summary} Reading your sheets…`;
  try {
    const sheets = await readSheets();
    if (!sheets) {
      el('message').textContent = `${summary} Add your Google key in Settings to see which are new.`;
      return;
    }
    const today = centralDate(new Date());
    const decisions = jobs.map(job => decide(job, sheets.rules, sheets.savedIds, today));
    const count = state => decisions.filter(d => d.state === state).length;
    el('jobs').replaceChildren(...jobs.map((job, i) => jobItem(job, decisions[i])));
    el('message').textContent =
      `${summary} ${count('new')} new, ${count('saved')} already saved, ${count('filtered')} filtered out.`;
  } catch (e) {
    el('message').textContent = `${summary} Not checked against your sheets: ${e.message}`;
  }
}

function jobItem(job, decision) {
  const li = document.createElement('li');
  const title = document.createElement('strong');
  title.textContent = job.title;
  const facts = [job.location, job.posted_at, job.salary].filter(Boolean).join(' · ');
  const own = isCompanyForm(job.job_url);
  if (decision) {
    const tag = document.createElement('span');
    tag.className = 'tag';
    tag.dataset.state = decision.state;
    tag.textContent = decision.label;
    li.append(line(tag));
  }
  li.append(
    line(title),
    line(link(job.company_url, job.company), ` · ${facts}`),
    line(own ? 'Company link: ' : 'No company link, only: ', link(job.job_url)),
  );
  return li;
}

async function runInPage(tabId, func) {
  const [frame] = await chrome.scripting.executeScript({ target: { tabId }, func });
  return frame.result;
}

async function analyze() {
  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
  // Chrome hides the URL of any site the extension has no access to.
  if (!tab?.url) {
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
    if (facts.nextDataJobs > 0) await showJobs(tab.id);
  } catch (e) {
    show('error', e.message);
  }
}

async function save() {
  try {
    const html = await runInPage(analyzedTab, () => document.documentElement.outerHTML);
    const link = document.createElement('a');
    link.href = URL.createObjectURL(new Blob([html], { type: 'text/html' }));
    link.download = `page-${el('result').dataset.kind}.html`;
    link.click();
    URL.revokeObjectURL(link.href);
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
    await readSite(await connect(account), jobsSheetId, SITE);
    await saveSettings({ account, jobsSheetId });
    el('key').value = '';
    say('Connected. The key is saved for signing only; its text is not kept.');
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
el('connect').addEventListener('click', connectSheets);
el('forget').addEventListener('click', forget);
el('analyze').addEventListener('click', analyze);
el('save').addEventListener('click', save);
el('copy').addEventListener('click', () => navigator.clipboard.writeText(el('report').textContent));
