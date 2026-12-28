import { classify, collectFacts, collectStructure } from './analyze.js';
import { DEFAULT_ROW, readSite, sheetId } from './control.js';
import { resolve } from './criteria.js';
import { INTERVALS_H, cleanTitles } from './edit.js';
import { GITHUB, filterTexts, searchAddress } from './github.js';
import { connect, importKey } from './google.js';
import { collectPage, decideAll, readSheets, runInPage, summarize } from './reader.js';
import { getRun } from './runs.js';
import { runsHere, setRunsHere } from './schedule.js';
import { getSearch, saveSearch, searchesIn } from './searches.js';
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
const labelOf = site => (SITES[site] ?? STUDIED[site] ?? GITHUB[site])?.LABEL ?? site;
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

const notices = new Map(); // what your last change or click did, by site
const changing = new Set(); // sites whose change is on its way to the sheet

/** Makes a change in the sheet and says how it went on the site's card; true when it worked. */
async function change(site, what, success) {
  changing.add(site);
  notices.delete(site);
  showSites();
  const { error } = await chrome.runtime.sendMessage({ action: 'change', site, change: what }).catch(e => ({ error: e.message }));
  changing.delete(site);
  notices.set(site, error ? { text: `Nothing changed: ${error}`, error: true } : { text: success });
  await showSites();
  return !error;
}

function siteSwitch(site, run) {
  const on = Boolean(run.schedule?.active);
  const button = make('button', '', 'switch');
  button.dataset.action = 'switch';
  button.setAttribute('role', 'switch');
  button.setAttribute('aria-checked', String(on));
  button.setAttribute('aria-label', `Run ${labelOf(site)} by itself`);
  button.disabled = Boolean(run.switching) || !run.schedule;
  button.addEventListener('click', () => {
    button.disabled = true;
    if (SITES[site]) chrome.runtime.sendMessage({ action: 'switch', site, on: !on });
    else change(site, { on: !on }, on ? 'Turned off in your sheet.' : 'Turned on in your sheet. GitHub starts it within about an hour if it is due.');
  });
  return button;
}

const hoursText = h => (h % 24 || h === 24 ? `${h} hour${h === 1 ? '' : 's'}` : `${h / 24} days`);

/** "Check every": one of the choices, plus the sheet's own number when it is another. */
function intervalMenu(site, run) {
  const hours = run.schedule?.intervalMs ? run.schedule.intervalMs / 3_600_000 : SITES[site].INTERVAL_HOURS;
  const menu = make('select', '');
  menu.dataset.action = 'interval';
  menu.setAttribute('aria-label', `Check ${labelOf(site)} every`);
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
    const hours = Number(menu.value);
    if (SITES[site]) chrome.runtime.sendMessage({ action: 'interval', site, hours });
    else change(site, { hours }, `Saved in your sheet: every ${hoursText(hours)}.`);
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

async function activeTab() {
  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
  return tab;
}

// Chrome hides the address of any site the extension has no access to.
const isOn = (tab, { START_URL }) => Boolean(tab?.url) && new URL(tab.url).origin === new URL(START_URL).origin;

/** The address of the search in front of you, from its first page; throws when it isn't a search. */
async function openSearch(site) {
  const module = SITES[site] ?? STUDIED[site] ?? GITHUB[site];
  const tab = await activeTab();
  if (!isOn(tab, module)) throw new Error(`Open your ${module.LABEL} search in this window first.`);
  if (GITHUB[site]) return searchAddress(site, tab.url);
  const facts = await runInPage(tab.id, collectFacts);
  const { kind } = classify(facts);
  if (kind === 'check' || kind === 'blocked') throw new Error('This page is a bot check or a block, not a search.');
  if (!SITES[site]) return facts.url;
  if (!module.isSearch(facts.url) || (kind !== 'jobs' && facts.nextDataJobs !== 0)) {
    throw new Error('This page is not a job search. Open the list of jobs first.');
  }
  return module.pageUrl(facts.url, 1);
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
  noticeButton(site, 'record', 'Record search from open tab', async () => saveSearch(site, await openSearch(site)), 'Recorded. Open site now opens this search.');

function button(action, label, onClick, className = '') {
  const node = make('button', label, className);
  node.dataset.action = action;
  node.addEventListener('click', onClick);
  return node;
}

/** Adds the search in the open tab to the site's list. */
async function addSearch(site) {
  let add;
  try {
    add = await openSearch(site);
  } catch (e) {
    notices.set(site, { text: `Nothing changed: ${e.message}`, error: true });
    return showSites();
  }
  return change(site, { add }, 'Search added. Every run reads all the searches in the list.');
}

function chips(site, url) {
  const list = make('ul', '', 'chips');
  const { pathname, searchParams } = new URL(url);
  const { START_URL, filterTexts: own } = SITES[site] ?? GITHUB[site] ?? STUDIED[site];
  const texts = [...searchParams]
    .filter(([name]) => name !== 'page')
    .flatMap(([name, value]) => (own ?? filterTexts)(name, value));
  // Some sites keep the title in the path, such as /full-stack-engineer-jobs.
  if (pathname !== new URL(START_URL).pathname) {
    texts.unshift(decodeURIComponent(pathname.split('/').filter(Boolean).at(-1) ?? '').replaceAll('-', ' '));
  }
  list.append(...texts.map(text => make('li', text)));
  return list;
}

function noticeOf(site) {
  const notice = notices.get(site);
  return notice ? [make('div', notice.text, notice.error ? 'notice error' : 'notice')] : [];
}

/** The recorded searches, each read on its own in every run. */
function searchBox(site, searches) {
  const busy = changing.has(site);
  const list = make('ol', '', 'searches');
  for (const url of searches.length ? searches : [(SITES[site] ?? GITHUB[site]).START_URL]) {
    const item = make('li', '');
    if (!searches.length && GITHUB[site]) item.append(make('div', 'Built-in: remote software jobs'));
    else item.append(chips(site, url));
    const row = box('links', link(url, 'Open it'));
    if (searches.length) {
      const remove = button('remove', 'Remove', () => change(site, { remove: url }, searches.length > 1 ? 'Search removed.' : 'Search removed. The built-in search is used again.'));
      remove.setAttribute('aria-label', `Remove search ${searches.indexOf(url) + 1}`);
      remove.disabled = busy;
      row.append(remove);
    }
    item.append(row);
    list.append(item);
  }
  const add = button('record', 'Add search from open tab', () => addSearch(site));
  add.disabled = busy;
  return section(
    `${site}:search`,
    searches.length ? `Your searches (${searches.length}, recorded in your sheet)` : 'Your searches (built-in)',
    list,
    make('p', `Set the filters on the site, for example one title, then click Add. Add another for the next title.${searches.length ? '' : ' Your first search replaces the built-in one.'}`, 'muted'),
    add,
  );
}

const drafts = new Map(); // title lists being edited, by site; kept while the cards are drawn again

/** Edits "Title has one of" and "none of": for one site, or the lists every site starts from. */
function titlesEditor(site, criteria, own) {
  const isDefault = site === DEFAULT_ROW;
  const busy = changing.has(site);
  const draft = drafts.get(site);
  const ownTitles = !isDefault && (own.title_include || own.title_exclude);
  const save = async (titles, success) => {
    if (await change(site, { titles }, success)) drafts.delete(site);
    showSites();
  };
  const row = make('div', '', 'buttons');
  if (!draft) {
    row.append(button('edit-titles', isDefault ? 'Edit titles for every site' : 'Edit titles for this site', () => {
      const [include, exclude] = [criteria.title_include, criteria.title_exclude].map(t => t.join('\n'));
      drafts.set(site, { include, exclude, before: { include, exclude } });
      showSites();
    }));
    if (ownTitles) {
      row.append(button('default-titles', 'Use the default titles', () =>
        save({ title_include: null, title_exclude: null }, 'This site uses the default titles again.')));
    }
    for (const b of row.children) b.disabled = busy;
    return [row];
  }
  const area = (name, label) => {
    const text = make('textarea', '');
    text.dataset.action = `titles-${name}`;
    text.rows = Math.min(16, draft[name].split('\n').length + 1);
    text.spellcheck = false;
    text.value = draft[name];
    text.addEventListener('input', () => (draft[name] = text.value));
    const wrap = make('label', label);
    wrap.append(text);
    return wrap;
  };
  const submit = button('save-titles', 'Save titles', () => {
    // Only a list you changed is sent, so the other one keeps following the default.
    const titles = {};
    for (const name of ['include', 'exclude']) {
      if (draft[name] !== draft.before[name]) titles[`title_${name}`] = cleanTitles(draft[name].split('\n'));
    }
    if (Object.keys(titles).length) return save(titles, isDefault ? 'Titles saved for every site without its own.' : 'Titles saved for this site.');
    drafts.delete(site);
    return showSites();
  }, 'primary');
  const cancel = button('cancel-titles', 'Cancel', () => {
    drafts.delete(site);
    showSites();
  });
  submit.disabled = cancel.disabled = busy;
  row.append(submit, cancel);
  return [area('include', 'Titles you want, one per line'), area('exclude', 'Skip titles with these words, one per line'), row];
}

const COUNTRY = new Intl.DisplayNames(['en'], { type: 'region' });

function countryName(code) {
  try {
    return COUNTRY.of(code);
  } catch {
    return code; // region codes of our own, such as LATAM
  }
}

function criteriaNote(site, changes) {
  if (site === DEFAULT_ROW) return 'Used by every site that has no titles of its own. Sites with a search box are searched once per title.';
  if (changes.title_include || changes.title_exclude) return 'This site has its own titles.';
  return Object.keys(changes).length ? 'Default titles, with other changes for this site.' : 'Default criteria, the same for every site.';
}

/** Which jobs are saved: the sheet's default criteria, with the site's own changes on top. */
function criteriaBox(site, defaults, own = '') {
  const key = `${site}:criteria`;
  if (!defaults) return section(key, 'Jobs to save', make('p', 'Not read from your sheet yet.', 'muted'));
  let c;
  try {
    c = resolve(defaults, own, SITES[site]?.OPTION_KEYS);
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
    `Jobs to save${site === DEFAULT_ROW ? ' from every site' : ''}: ${c.title_include.length} titles, ${c.work_modes.join(' or ')}, last ${c.max_age_days} days`,
    ...groups.flatMap(([label, values]) => {
      const list = make('ul', '', 'chips');
      list.append(...values.map(v => make('li', v)));
      return [make('div', label, 'muted'), list];
    }),
    make('p', `${criteriaNote(site, changes)} The rest is in the criteria column of your Scrapers tab.`, 'muted'),
    ...(STUDIED[site] ? [] : titlesEditor(site, c, changes)),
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

function automaticPanel(site, run, text) {
  const words = line(make('h3', 'Automatic runs'), make('div', text, 'muted'));
  const { menu, hours } = intervalMenu(site, run);
  const every = make('label', 'Check every', 'every');
  every.append(menu);
  return { panel: box('panel', box('auto', words, siteSwitch(site, run)), every), hours };
}

function siteCard(site, run, defaults, here) {
  const searches = searchesIn(run.schedule?.criteria);
  const elsewhere = runElsewhere(run);
  const look = elsewhere?.look ?? lookOf(run.state, run.message);
  const summary = summaryText(run, look, elsewhere, here);
  const { card, body } = foldingCard(site, SITES[site], look, RUN_LABELS[look], summary, run.finishedAt);
  const { panel: automatic, hours } = automaticPanel(site, run, scheduleText(run, here));
  const reaches = (searches.length ? searches : [SITES[site].START_URL]).map(SITES[site].reachHours).filter(Boolean);
  const reach = reaches.length ? Math.min(...reaches) : null;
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
  body.append(row, ...noticeOf(site), criteriaBox(site, defaults, run.schedule?.criteria), searchBox(site, searches));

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

/** What each title search found, from the `searches` cell the scraper writes. */
function titleResults(site, cell) {
  if (!cell) return [];
  const list = make('ul', '', 'plain');
  list.append(...cell.split(' · ').map(part => {
    const [title, result] = part.split(/: (?=[^:]*$)/);
    const item = make('li', '');
    item.append(make('b', title), ` ${result ?? ''}`);
    return item;
  }));
  return [section(`${site}:results`, `Searched by title (${list.childElementCount})`, list)];
}

const OWN_TITLES = ['theirstack']; // keeps its titles in its own project, not in the criteria column

/** A site read on GitHub: the same switch, interval, searches and titles, without running it here. */
function githubCard(o, defaults) {
  const { site, enabled, status, lastRunAt, counts, error, nextRunAt } = o;
  // Just switched on, the row says "disabled" until the site's next run.
  const waiting = !status || status === 'disabled';
  const look = !enabled ? 'stopped' : waiting ? 'idle' : status === 'ok' ? 'done' : 'problem';
  const label = !enabled ? 'Off' : waiting ? 'On, waiting' : status === 'ok' ? 'OK' : status;
  const last = [lastRunAt && time(lastRunAt), counts].filter(Boolean).join(' · ');
  const { card, body } = foldingCard(site, { LABEL: labelOf(site) }, look, label, last || 'Not run yet', lastRunAt);
  const busy = changing.has(site);
  const next = nextRunAt <= Date.now() ? 'Next run starts soon.' : `Next run about ${time(nextRunAt)}.`;
  const text = busy ? 'Updating your sheet…' : enabled ? `On, on GitHub. ${next}` : 'Off.';
  if (o.editable) {
    const run = { switching: busy, schedule: { active: enabled, intervalMs: o.intervalMs } };
    body.append(automaticPanel(site, run, text).panel);
  }
  if (enabled && error) body.append(make('div', error, 'status'));
  body.append(...noticeOf(site));
  if (OWN_TITLES.includes(site)) {
    body.append(make('p', 'Its titles are set in its own project, not here.', 'muted'));
  } else if (o.editable) {
    if (GITHUB[site]) body.append(searchBox(site, searchesIn(o.criteria)));
    body.append(...titleResults(site, o.searches), criteriaBox(site, defaults, o.criteria));
  }
  return card;
}

function githubCards(others, defaults) {
  const order = o => (!o.enabled ? 2 : ['ok', '', 'disabled'].includes(o.status) ? 1 : 0); // problems first
  const sorted = [...others].sort((a, b) => order(a) - order(b) || labelOf(a.site).localeCompare(labelOf(b.site)));
  const on = others.filter(o => o.enabled).length;
  const problems = others.filter(o => order(o) === 0).length;
  const title = `Read on GitHub (${on} on, ${others.length - on} off${problems ? `, ${problems} with a problem` : ''})`;
  const node = section('others', title, ...sorted.map(o => githubCard(o, defaults)));
  node.id = 'github';
  return node;
}

/** The titles and rules every site starts from. */
function defaultCard(defaults) {
  const card = box('card others', criteriaBox(DEFAULT_ROW, defaults), ...noticeOf(DEFAULT_ROW));
  card.dataset.site = DEFAULT_ROW;
  return card;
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
  // The browser drops the focus, and your place in a text, when a card is drawn again.
  const { selectionStart, selectionEnd, scrollTop } = document.activeElement ?? {};
  const { action } = document.activeElement?.dataset ?? {};
  const site = document.activeElement?.closest('[data-site]')?.dataset.site;
  el('sites').replaceChildren(
    ...waiting,
    ...cards.filter(c => !needsYou(c)),
    ...(toAdd.length ? [make('h2', `Waiting for a page report (${toAdd.length})`, 'group')] : []),
    ...toAdd,
    ...(defaultCriteria ? [defaultCard(defaultCriteria)] : []),
    ...(others.length ? [githubCards(others, defaultCriteria)] : []),
  );
  if (!action || !site) return;
  const focused = document.querySelector(`[data-site="${site}"] [data-action="${action}"]`);
  focused?.focus({ preventScroll: true });
  if (focused?.tagName === 'TEXTAREA') {
    focused.setSelectionRange(selectionStart, selectionEnd);
    focused.scrollTop = scrollTop;
  }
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
