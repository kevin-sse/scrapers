import { classify, collectFacts, collectStructure } from './analyze.js';
import { readSite, sheetId } from './control.js';
import { resolve } from './criteria.js';
import { connect, importKey } from './google.js';
import { collectPage, decideAll, readSheets, runInPage, summarize } from './reader.js';
import { getRun } from './runs.js';
import { INTERVALS_H, runsHere, setRunsHere } from './schedule.js';
import { getSearch, saveSearch, searchIn } from './searches.js';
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
  stopped: 'Stopped',
  done: 'Done',
};
const BUTTON_HINTS = {
  start: 'In a background tab',
  open: 'Watch it in a new tab',
  resume: 'After you pass the check',
};
const BUTTONS = {
  idle: [['start', 'Run now'], ['open', 'Open and read']],
  reading: [['open', 'Show page'], ['stop', 'Stop']],
  check: [['open', 'Show page'], ['resume', 'Resume'], ['stop', 'Stop']],
  problem: [['start', 'Run now'], ['open', 'Open and read']],
  done: [['start', 'Run now'], ['open', 'Open and read']],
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
    line(job.company_url ? link(job.company_url, job.company) : job.company, ` · ${facts}`),
    line(own ? 'Company link: ' : 'No company link, only: ', link(job.job_url)),
  );
  return li;
}

const time = iso =>
  new Date(iso).toLocaleString(undefined, { month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit' });

const opened = new Set(); // sections you opened, kept while the card is drawn again

function section(key, title, ...content) {
  const details = make('details', '');
  details.open = opened.has(key);
  details.addEventListener('toggle', () => (details.open ? opened.add(key) : opened.delete(key)));
  details.append(make('summary', title), ...content);
  return details;
}

/** A run you ended yourself is not a problem. */
const lookOf = (result, message) =>
  result === 'problem' && /^(Stopped|Turned off)\.$/.test(message) ? 'stopped' : result;

function actionButton(site, action, label) {
  const button = make('button', label, ['start', 'save', 'resume'].includes(action) ? 'primary' : '');
  if (BUTTON_HINTS[action] && label !== 'Show page') button.append(make('small', BUTTON_HINTS[action]));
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

const hoursText = h => (h % 24 || h === 24 ? `${h} hour${h === 1 ? '' : 's'}` : `${h / 24} days`);

/** "Check every": one of the choices, plus the sheet's own number when it is another. */
function intervalMenu(site, run) {
  const hours = run.schedule?.intervalMs ? run.schedule.intervalMs / 3_600_000 : SITES[site].INTERVAL_HOURS;
  const menu = make('select', '');
  menu.dataset.action = 'interval';
  menu.setAttribute('aria-label', `Check ${SITES[site].LABEL} every`);
  for (const h of [...new Set([...INTERVALS_H, hours])].sort((a, b) => a - b)) {
    const option = make('option', hoursText(h));
    option.value = h;
    option.selected = h === hours;
    option.disabled = !INTERVALS_H.includes(h);
    menu.append(option);
  }
  menu.disabled = Boolean(run.switching) || !run.schedule;
  menu.addEventListener('change', () => {
    menu.disabled = true;
    chrome.runtime.sendMessage({ action: 'interval', site, hours: Number(menu.value) });
  });
  return { menu, hours };
}

function scheduleText(run, here) {
  if (run.switching) return 'Updating your sheet…';
  if (!run.schedule) return 'Not read from your sheet yet';
  if (run.schedule.missing) return 'Off. A row is added to your sheet when you first run it.';
  if (!run.schedule.active) return 'Off. It runs only when you click.';
  if (run.state === 'reading') return 'On. Running now.';
  if (run.state === 'check') return 'On. Waiting for you.';
  if (!here) return `On, but not in this browser. Due about ${time(run.schedule.nextRunAt)}.`;
  if (run.schedule.nextRunAt <= Date.now()) return 'On. Next run starts within a few minutes.';
  return `On. Next run about ${time(run.schedule.nextRunAt)}.`;
}

function box(className, ...parts) {
  const div = line(...parts);
  div.className = className;
  return div;
}

const NEEDS_YOU = ['check', 'problem'];
let views = {}; // {key, open} by site: cards you opened or closed yourself

/** Open when the site needs you, unless you closed it since; other sites stay as you left them. */
function isOpen(site, look, finishedAt) {
  const needsYou = NEEDS_YOU.includes(look);
  const key = needsYou ? `${look}:${finishedAt ?? ''}` : 'fine';
  const view = views[site];
  return { key, open: view?.key === key ? view.open : needsYou };
}

/** A card whose head opens and closes the rest: {card, body}. */
function foldingCard(site, { LABEL }, look, label, summary, finishedAt) {
  const card = make('section', '', 'card');
  card.dataset.site = site;
  card.dataset.state = look;
  const logo = make('span', LABEL[0].toUpperCase(), 'logo');
  logo.style.background = `hsl(${[...site].reduce((sum, c) => (sum * 31 + c.charCodeAt(0)) % 360, 7)} 55% 32%)`;
  logo.setAttribute('aria-hidden', 'true');
  const names = make('span', '', 'names');
  names.append(make('b', LABEL), make('span', summary, 'muted'));
  const { key, open } = isOpen(site, look, finishedAt);
  const head = make('button', '', 'head');
  head.dataset.action = 'fold';
  head.setAttribute('aria-expanded', String(open));
  head.append(logo, names, make('span', label, 'pill'));
  head.addEventListener('click', () =>
    chrome.storage.local.set({ views: { ...views, [site]: { key, open: !open } } }));
  const title = make('h2', '');
  title.append(head);
  const body = make('div', '', 'body');
  body.hidden = !open;
  card.append(title, body);
  return { card, body };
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
  const { error } = await chrome.runtime.sendMessage({ action: 'record', site, url: module.pageUrl(facts.url, 1) });
  if (error) throw new Error(error);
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
  noticeButton(site, 'record', 'Record search from open tab', () => recordSearch(site), SITES[site] ? 'Recorded in your sheet. Every browser opens this search from now on.' : 'Recorded. Open site now opens this search.');

function chips(site, url) {
  const list = make('ul', '', 'chips');
  for (const [name, value] of new URL(url).searchParams) {
    if (name === 'page') continue;
    const texts = SITES[site]?.filterTexts(name, value) ?? [`${name}: ${value}`];
    list.append(...texts.map(text => make('li', text)));
  }
  return list;
}

function noticeOf(site) {
  const notice = notices.get(site);
  return notice ? [make('div', notice.text, notice.error ? 'notice error' : 'notice')] : [];
}

function searchBox(site, search) {
  const url = search ?? SITES[site].START_URL;
  return section(
    `${site}:search`,
    search ? 'Your search (recorded in your sheet)' : 'Your search (built-in)',
    chips(site, url),
    make('p', 'To change it: set filters on the site, then click Record.', 'muted'),
    recordButton(site),
  );
}

const COUNTRY = new Intl.DisplayNames(['en'], { type: 'region' });

function countryName(code) {
  try {
    return COUNTRY.of(code);
  } catch {
    return code; // region codes of our own, such as LATAM
  }
}

/** Which jobs are saved: the sheet's default criteria, with the site's own changes on top. */
function criteriaBox(site, defaults, own = '') {
  const key = `${site}:criteria`;
  if (!defaults) return section(key, 'Jobs to save', make('p', 'Not read from your sheet yet.', 'muted'));
  let c;
  try {
    c = resolve(defaults, own, SITES[site]?.OPTION_KEYS ?? []);
  } catch (e) {
    return section(key, 'Jobs to save: needs a fix', make('p', e.message, 'error'));
  }
  const places = c.countries.map(countryName);
  if (c.accept_worldwide) places.push('Worldwide');
  if (c.accept_unknown_country) places.push('Country not given');
  const groups = [
    ['Title has one of', c.title_include],
    ['Title has none of', c.title_exclude],
    ['Open to', places],
    ['Work', c.work_modes],
    ['Posted', [`Last ${c.max_age_days} days`]],
    ['Not these companies', c.companies_exclude],
    ['Dropped when marked', c.drop_flags],
  ].filter(([, values]) => values.length);
  const { source, ...changes } = own.trim() ? JSON.parse(own.replace(/[“”]/g, '"')) : {};
  return section(
    key,
    `Jobs to save: ${c.title_include.length} titles, ${c.work_modes.join(' or ')}, last ${c.max_age_days} days`,
    ...groups.flatMap(([label, values]) => {
      const list = make('ul', '', 'chips');
      list.append(...values.map(v => make('li', v)));
      return [make('div', label, 'muted'), list];
    }),
    make('p', `${Object.keys(changes).length ? 'Default criteria with changes for this site.' : 'Default criteria, the same for every site.'} To change them, edit the criteria column in your Scrapers tab.`, 'muted'),
  );
}

function studiedCard(site, search, defaults) {
  const { LABEL, START_URL } = STUDIED[site];
  const { card, body } = foldingCard(site, STUDIED[site], 'setup', 'Not ready', 'Needs a page report');
  body.append(make('div', 'This site can\'t be read yet. These steps give the details needed to add it.', 'status'));
  const open = make('button', 'Open site', 'primary');
  open.dataset.action = 'open';
  open.addEventListener('click', () => chrome.tabs.create({ url: search?.url ?? START_URL }));
  const report = noticeButton(site, 'report', 'Copy report', async () => {
    if (!isOn(await activeTab(), STUDIED[site])) throw new Error(`Open a ${LABEL} page in this window first.`);
    await analyze();
    if (!el('report').textContent) throw new Error(el('message').textContent);
    await navigator.clipboard.writeText(el('report').textContent);
  }, 'Report copied.');
  const steps = make('ol', '', 'steps');
  const recorded = search ? `Recorded ${time(search.recordedAt)}` : 'Remembers your filters';
  for (const [text, button] of [
    ['Open the site. It starts at software engineer jobs; add your other filters.', open],
    [recorded, recordButton(site)],
    ['Copy the page details and paste them in the chat', report],
  ]) {
    const step = make('li', '');
    step.append(make('div', text), button);
    steps.append(step);
  }
  body.append(steps, ...noticeOf(site), criteriaBox(site, defaults));
  return card;
}

// Jobs this run saved still count as new to you.
const groupOf = decision => (decision?.savedNow ? 'new' : decision?.state);

/** The line under the site's name, which is all a closed card shows. */
function summaryText(run, look, elsewhere, here) {
  if (look === 'reading') return run.message;
  if (look === 'check' && elsewhere) return 'Bot check in another browser';
  if (look === 'check') return 'Pass the bot check, then click Resume';
  const jobs = (run.jobs ?? []).filter(j => j.decision);
  const found = jobs.length ? `${jobs.filter(j => groupOf(j.decision) === 'new').length} new` : '';
  const theirs = /new (\d+)/.exec(elsewhere?.counts ?? '')?.[1];
  const result = elsewhere ? theirs && `${theirs} new` : found;
  const { active, nextRunAt } = run.schedule ?? {};
  const next = !active ? 'automatic runs off' : here ? `next run about ${time(nextRunAt)}` : 'not automatic in this browser';
  return [result, next].filter(Boolean).join(' · ');
}

/** The last run in the sheet when it wasn't this browser's: {text, look, counts}, or null. */
function runElsewhere({ state, finishedAt, schedule }) {
  const { own, lastRunAt, status, counts, error } = schedule ?? {};
  if (!own || ['reading', 'check'].includes(state)) return null;
  if (status === 'needs_check') {
    return { text: 'Another browser waits for you to pass a bot check there.', look: 'check', counts: '' };
  }
  // This browser's own run is reported a moment after it ends.
  if (!lastRunAt || lastRunAt < (Date.parse(finishedAt) || 0) + 60_000) return null;
  const text = `Last run in another browser, ${time(lastRunAt)}: ${error || counts || 'done'}`;
  return { text, look: error ? 'problem' : 'done', counts };
}

function siteCard(site, run, defaults, here) {
  const search = searchIn(run.schedule?.criteria);
  const elsewhere = runElsewhere(run);
  const look = elsewhere?.look ?? lookOf(run.state, run.message);
  const summary = summaryText(run, look, elsewhere, here);
  const { card, body } = foldingCard(site, SITES[site], look, RUN_LABELS[look], summary, run.finishedAt);
  const words = line(make('h3', 'Automatic runs'), make('div', scheduleText(run, here), 'muted'));
  const { menu, hours } = intervalMenu(site, run);
  const every = make('label', 'Check every', 'every');
  every.append(menu);
  const automatic = box('panel', box('auto', words, siteSwitch(site, run)), every);
  const reach = SITES[site].reachHours(search ?? SITES[site].START_URL);
  if (reach && hours > reach) {
    automatic.append(make('p', `Your search shows only the last ${hoursText(reach)}, so a longer wait misses jobs.`, 'error'));
  }
  body.append(automatic);
  if (run.switchError) body.append(make('div', run.switchError, 'notice error'));

  const jobs = run.jobs ?? [];
  const group = state => jobs.filter(j => groupOf(j.decision) === state);
  const unsaved = jobs.filter(j => j.decision?.state === 'new').length;
  const decided = jobs.some(j => j.decision);
  if (elsewhere) {
    body.append(make('div', elsewhere.text, 'status'));
  } else if (run.state !== 'done' || !decided) {
    const status = make('div', run.message || 'Click Run now to read this site.', 'status');
    if (look === 'problem') {
      // Saving afterwards replaces the message, but the reason is still in the history.
      const reason = run.history[0]?.message ?? run.message;
      status.replaceChildren(make('b', 'What happened: '), reason);
      if (reason !== run.message) status.append(line(run.message));
      status.append(make('div', 'Click Run now to try again. Past runs are in History below.', 'muted'));
    }
    body.append(status);
  }
  if (decided) {
    const counts = make('div', '', 'counts');
    for (const [state, label] of Object.entries(JOB_GROUPS)) {
      const count = line(make('b', String(group(state).length)), make('span', label));
      count.dataset.state = state;
      counts.append(count);
    }
    body.append(counts);
  }

  const buttons = [...BUTTONS[run.state]];
  // Runs save by themselves, so jobs are only left over when that failed.
  if (unsaved && run.state === 'problem') {
    buttons.unshift(['save', `Try saving again (${unsaved})`]);
  }
  const row = box('buttons', ...buttons.map(([action, label]) => actionButton(site, action, label)));
  body.append(row, ...noticeOf(site), criteriaBox(site, defaults, run.schedule?.criteria), searchBox(site, search));

  for (const [state, label] of Object.entries(JOB_GROUPS)) {
    const list = document.createElement('ol');
    list.append(...group(state).map(jobItem));
    if (list.childElementCount) {
      body.append(section(`${site}:${state}`, `${label} (${list.childElementCount})`, list));
    }
  }
  if (run.history.length) {
    const past = run.history.slice(0, HISTORY_SHOWN).map(h => {
      const result = lookOf(h.result, h.message);
      const entry = line(make('b', `${time(h.at)} · ${RUN_LABELS[result]}`));
      entry.dataset.state = result;
      entry.append(line([CHECK_LABELS[h.check], h.message].filter(Boolean).join(' ')));
      entry.className = 'past';
      return entry;
    });
    body.append(section(`${site}:history`, 'History', ...past));
  }
  return card;
}

/** The sites the other scrapers read, so every site is visible in one place. */
function otherCard(others) {
  const rows = others.map(o => {
    // Just switched on, the row says "disabled" until the site's next run.
    const waiting = !o.status || o.status === 'disabled';
    const state = !o.enabled ? 'stopped' : waiting ? 'idle' : o.status === 'ok' ? 'done' : 'problem';
    const label = !o.enabled ? 'off' : waiting ? 'on, waiting for its next run' : o.status;
    const row = box('other', make('b', o.site), make('span', label, 'pill'));
    row.append(make('div', [o.lastRunAt && time(o.lastRunAt), o.counts].filter(Boolean).join(' · '), 'muted'));
    row.dataset.state = state;
    return row;
  });
  const on = others.filter(o => o.enabled).length;
  return box('card others', section('others', `Running without this extension (${on} on, ${others.length - on} off)`, ...rows));
}

async function showSites() {
  const names = Object.keys(SITES);
  const studied = Object.keys(STUDIED);
  const runs = await Promise.all(names.map(getRun));
  const searches = await Promise.all(studied.map(getSearch));
  views = (await chrome.storage.local.get('views')).views ?? {};
  const { others = [], defaultCriteria, syncedAt } = await chrome.storage.local.get(['others', 'defaultCriteria', 'syncedAt']);
  el('synced').textContent = syncedAt ? `Sheet read ${time(syncedAt)}` : 'Sheet not read yet';
  const here = await runsHere();
  el('here-switch').setAttribute('aria-checked', String(here));
  el('here-text').textContent = here
    ? 'Sites that are due start here while Chrome is open.'
    : 'Off. Sites run here only when you click. Other browsers are not affected.';
  const cards = names.map((site, i) => siteCard(site, runs[i], defaultCriteria, here));
  const toAdd = studied.map((site, i) => studiedCard(site, searches[i], defaultCriteria));
  const needsYou = card => NEEDS_YOU.includes(card.dataset.state);
  const waiting = cards.filter(needsYou);
  el('overview').textContent = `${cards.length} sites · ${waiting.length ? `${waiting.length} need attention` : 'all fine'}`;
  // The browser drops the focus when a card is drawn again.
  const { action } = document.activeElement?.dataset ?? {};
  const site = document.activeElement?.closest('[data-site]')?.dataset.site;
  el('sites').replaceChildren(
    ...waiting,
    ...cards.filter(c => !needsYou(c)),
    ...(toAdd.length ? [make('h2', `Waiting for a page report (${toAdd.length})`, 'group')] : []),
    ...toAdd,
    ...(others.length ? [otherCard(others)] : []),
  );
  if (action && site) document.querySelector(`[data-site="${site}"] [data-action="${action}"]`)?.focus();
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
    show('error', 'Open a page of one of the sites listed here first.');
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
    await refresh();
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

/** Reads the Scrapers tab again; cards redraw by themselves when it has changed. */
async function refresh() {
  el('refresh').disabled = true;
  el('refresh').textContent = 'Refreshing…';
  const { error } = await chrome.runtime.sendMessage({ action: 'refresh' }).catch(e => ({ error: e.message }));
  el('sync-error').textContent = error ? `Sheet not read: ${error}` : '';
  el('refresh').disabled = false;
  el('refresh').textContent = 'Refresh';
}

async function switchHere() {
  const on = !(await runsHere());
  await setRunsHere(on);
  if (on) chrome.runtime.sendMessage({ action: 'tick' });
}

showSettings();
showSites();
refresh();
// Any message starts the worker, which then corrects the badge and interrupted runs.
chrome.runtime.sendMessage({ action: 'wake' });
chrome.storage.local.onChanged.addListener(showSites);
el('refresh').addEventListener('click', refresh);
el('here-switch').addEventListener('click', switchHere);
el('connect').addEventListener('click', connectSheets);
el('forget').addEventListener('click', forget);
el('analyze').addEventListener('click', analyze);
el('save').addEventListener('click', save);
el('copy').addEventListener('click', () => navigator.clipboard.writeText(el('report').textContent));
