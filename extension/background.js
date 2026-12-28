import { classify, collectFacts } from './analyze.js';
import { collectPage, decideAll, readSheets, runInPage, saveNew, summarize } from './reader.js';
import { endRun, getRun, setRun } from './runs.js';
import { changeSite, isDue, noteRow, refreshAll, reportCheck, registerSite, reportEnd, reportStart } from './schedule.js';
import { addressesOf } from './searches.js';
import { SITES } from './sites.js';

// Each poll calls a Chrome API, which also keeps Chrome from stopping this worker mid-run.
const POLL_MS = 500;
const LOAD_LIMIT_MS = 60_000;
const CHECK_GRACE_MS = 15_000; // some checks clear by themselves
const UNKNOWN_GRACE_MS = 6_000;
const OTHER_PAGE_GRACE_MS = 10_000;
const PAGE_WAIT_MS = [5_000, 15_000]; // between pages: a random time in this range
const SEEN_LIMIT = 500;
// Where a run begins: which search (at), its page and job ids, and the pages read in all.
const FIRST_SEARCH = { at: 0, page: 1, searchIds: [], pages: 0 };
const PAGES_KEPT_MS = 30 * 60_000;

const ALARM = 'due';

const sleep = ms => new Promise(resolve => setTimeout(resolve, ms));

async function updateBadge() {
  const runs = await Promise.all(Object.keys(SITES).map(getRun));
  const waiting = runs.filter(r => r.state === 'check').length;
  await chrome.action.setBadgeBackgroundColor({ color: '#d93636' });
  await chrome.action.setBadgeText({ text: waiting ? String(waiting) : '' });
}

/** The run's tab, if it is still on the site; tab ids are reused after a restart. */
async function siteTab(run) {
  if (!run.tabId) return null;
  const tab = await chrome.tabs.get(run.tabId).catch(() => null);
  return tab?.url && new URL(tab.url).origin === new URL(run.url).origin ? tab : null;
}

/**
 * Watches the tab until it is clear what the page is: {kind, message}, or null if the run ended.
 * kind: jobs | empty | check | problem. Only looks; never reloads or clicks.
 */
async function watch(site, runId, tabId, page, checkGraceMs) {
  const deadline = Date.now() + LOAD_LIMIT_MS;
  let checkSince = null;
  let unknownSince = null;
  let otherPageSince = null;
  while (Date.now() < deadline) {
    if ((await getRun(site)).runId !== runId) return null;
    const tab = await chrome.tabs.get(tabId).catch(() => null);
    if (!tab) return { kind: 'problem', message: 'The page was closed before it was read.' };
    // Fails while the page is changing; the next poll tries again.
    const facts = await runInPage(tabId, collectFacts, { early: true }).catch(() => null);
    const loaded = tab.status === 'complete';
    // Just after moving on, the tab still shows the previous page.
    const shown = facts && page > 1 ? SITES[site].pageNumber(facts.url) : page;
    const other = facts && shown !== page && facts.nextDataJobs > 0;
    otherPageSince = loaded && other ? (otherPageSince ?? Date.now()) : null;
    // Asked for page 2, the site stays on page 1: there is no page 2.
    if (otherPageSince && Date.now() - otherPageSince >= OTHER_PAGE_GRACE_MS) {
      return { kind: 'empty', message: '' };
    }
    const { kind, message } = facts ? classify(facts) : {};
    // Half-loaded pages only tell whether the jobs or a check are there already.
    if (facts && shown === page && (loaded || kind === 'check' || facts.nextDataJobs > 0)) {
      if (facts.nextDataJobs > 0 && kind === 'jobs') return { kind, message };
      if (facts.nextDataJobs === 0 && (page > 1 || !facts.jobCards)) return { kind: 'empty', message };
      if (kind === 'jobs' || kind === 'blocked') return { kind: 'problem', message };
      if (kind === 'check') {
        checkSince ??= Date.now();
        unknownSince = null;
        if ((await getRun(site)).sawCheck !== 'you') await setRun(site, { sawCheck: 'auto' });
        if (Date.now() - checkSince >= checkGraceMs) return { kind, message };
      } else {
        unknownSince ??= Date.now();
        if (Date.now() - unknownSince >= UNKNOWN_GRACE_MS) return { kind: 'problem', message };
      }
    }
    await sleep(POLL_MS);
  }
  return { kind: 'problem', message: 'The page did not load within a minute.' };
}

/** Reads the run's searches one after another from its current page, or until a check needs you. */
async function readPages(site, runId, reading, resumedTab = null) {
  const run = await getRun(site);
  let { page, at = 0, searchIds = [], pages = page - 1, jobs } = run;
  const { maxPages, urls = [run.url], schedule, seen, criteriaKey, visible } = run;
  // After a change in the criteria or the searches, jobs dropped before may now fit, so read everything again.
  const lastRun = new Set(schedule?.active && seen?.criteriaKey === criteriaKey ? seen.ids : []);
  let tabId = resumedTab?.id;
  let oldTabId = null;
  let checkGraceMs = resumedTab ? 0 : CHECK_GRACE_MS;
  let problem = '';
  for (;;) {
    const url = urls[at];
    const search = urls.length > 1 ? `search ${at + 1} of ${urls.length}, ` : '';
    await setRun(site, { page, message: `Reading ${search}page ${page} of ${maxPages}…` });
    if (!tabId) {
      tabId = (await chrome.tabs.create({ url: SITES[site].pageUrl(url, page), active: Boolean(visible) })).id;
      await setRun(site, { tabId });
      if (oldTabId) await chrome.tabs.remove(oldTabId).catch(() => {});
      oldTabId = null;
    }
    const view = await watch(site, runId, tabId, page, checkGraceMs);
    if (!view) return;
    if (view.kind === 'check') {
      const message = checkGraceMs
        ? `Bot check on ${search}page ${page}. Open the page, pass it, then click Resume.`
        : 'Still a bot check. Pass it in the page, then click Resume.';
      await setRun(site, { state: 'check', message, sawCheck: 'you' });
      await updateBadge();
      await reportCheck(site);
      return;
    }
    if (view.kind === 'problem') {
      problem = `${search ? `Search ${at + 1}, page` : 'Page'} ${page}: ${view.message}`;
      break;
    }
    let ended = view.kind === 'empty';
    if (!ended) {
      const known = new Set(jobs.map(j => j.job_id));
      const inSearch = new Set(searchIds);
      const fresh = (await collectPage(site, tabId)).filter(j => !inSearch.has(j.job_id));
      jobs = [...jobs, ...fresh.filter(j => !known.has(j.job_id))];
      searchIds = [...searchIds, ...fresh.map(j => j.job_id)];
      pages += 1;
      if ((await getRun(site)).runId !== runId) return;
      await setRun(site, { jobs, searchIds, pages, readAt: Date.now() });
      // A page with nothing new means the site is repeating its last page.
      ended = page >= maxPages || !fresh.length;
      // Newest first: once half a page is known, the pages after it are too.
      ended ||= SITES[site].isNewestFirst(url) && fresh.filter(j => lastRun.has(j.job_id)).length * 2 >= fresh.length;
    }
    if (ended && at + 1 >= urls.length) break;

    const [shortest, longest] = PAGE_WAIT_MS;
    const waitMs = shortest + Math.random() * (longest - shortest);
    const seconds = Math.round(waitMs / 1000);
    await setRun(site, { message: `Read ${search}page ${page} of ${maxPages}. Next ${ended ? 'search' : 'page'} in ${seconds} s…` });
    await sleep(waitMs);
    if ((await getRun(site)).runId !== runId) return;
    checkGraceMs = CHECK_GRACE_MS;
    if (ended) {
      at += 1;
      page = 1;
      searchIds = [];
      await setRun(site, { at, page, searchIds, url: urls[at] });
      // A new tab: page 1 of the last search could pass for page 1 of this one.
      oldTabId = tabId;
      tabId = null;
      continue;
    }
    page += 1;
    const moved = await chrome.tabs
      .update(tabId, { url: SITES[site].pageUrl(url, page) })
      .catch(() => null);
    if (!moved) tabId = null; // you closed it; the next round opens a new one
  }
  await finish(site, runId, { tabId, pages, jobs, problem }, reading);
}

async function fail(site, message, extra = {}) {
  await endRun(site, 'problem', message, extra);
  await reportEnd(site, message.startsWith('criteria') ? 'bad_criteria' : 'error', message);
}

/** Checks the jobs against the sheets and saves the new ones. */
async function finish(site, runId, { tabId, pages, jobs, problem: pageProblem }, reading) {
  let problem = pageProblem;
  if (!jobs.length && problem) return fail(site, problem);
  await setRun(site, { message: 'Checking the jobs against your sheets…' });
  let decided = await decideAll(jobs, reading);
  if ((await getRun(site)).runId !== runId) return;
  const summary = decided.length
    ? `${pages} ${pages === 1 ? 'page' : 'pages'}, ${summarize(decided)}`
    : 'The site has no jobs for this search right now.';
  let message = problem ? `${problem} Before that: ${summary}` : summary;
  const count = state => decided.filter(j => j.decision.state === state).length;
  const matched = decided.length - count('filtered');
  const cells = { last_counts: `fetched ${decided.length} · matched ${matched} · new ${count('new')}` };
  if (count('new')) {
    await setRun(site, { message: 'Saving the new jobs…' });
    try {
      const saved = await saveNew(site, decided);
      decided = saved.jobs;
      cells.last_tab = saved.tab;
      message += ` Saved ${saved.added} to the ${saved.tab} tab.`;
    } catch (e) {
      problem = `Not saved: ${e.message}`;
      message = `${problem} Click Try saving again. ${message}`;
    }
    if ((await getRun(site)).runId !== runId) return;
  }
  const extra = { jobs: decided };
  const { schedule, seen, criteriaKey } = await getRun(site);
  if (schedule?.active && !problem) {
    const old = seen?.criteriaKey === criteriaKey ? seen.ids : [];
    const ids = [...new Set([...decided.map(j => j.job_id), ...old])].slice(0, SEEN_LIMIT);
    extra.seen = { criteriaKey, ids };
  }
  await endRun(site, problem ? 'problem' : 'done', message, extra);
  await reportEnd(site, problem ? 'error' : 'ok', problem, cells);
  const tab = await chrome.tabs.get(tabId).catch(() => null);
  // Left open if you are looking at it.
  if (tab && !tab.active) await chrome.tabs.remove(tabId);
}

const saving = new Set();

const actions = {
  /** `visible` opens the page in front of you instead of in the background. */
  async start(site, { visible = false } = {}) {
    if (saving.has(site)) return;
    if (['reading', 'check'].includes((await getRun(site)).state)) return;
    const runId = crypto.randomUUID();
    const begin = { state: 'reading', message: 'Reading your sheets…', runId, sawCheck: 'none' };
    await setRun(site, { ...begin, visible, tabId: null, page: 1, jobs: [], startedAt: Date.now() });
    await registerSite(site);
    const reading = await readSheets(site);
    if ((await getRun(site)).runId !== runId) return;
    await noteRow(site, reading.row);
    const { source } = reading.rules;
    const recorded = addressesOf(source);
    const urls = recorded.length ? recorded : [SITES[site].START_URL];
    const maxPages = source.max_pages ?? SITES[site].MAX_PAGES;
    const criteriaKey = [reading.row.defaultCriteria, reading.row.criteria, ...urls].join('\n');
    await setRun(site, { ...FIRST_SEARCH, urls, url: urls[0], maxPages, criteriaKey });
    await reportStart(site);
    await readPages(site, runId, reading);
  },

  async resume(site) {
    const run = await getRun(site);
    if (run.state !== 'check') return;
    const runId = crypto.randomUUID();
    // New jobs push old ones down the pages, so an old start would leave a gap.
    const stale = run.page > 1 && Date.now() - run.readAt > PAGES_KEPT_MS;
    const restart = stale ? { ...FIRST_SEARCH, url: run.urls?.[0] ?? run.url, jobs: [] } : {};
    await setRun(site, { ...restart, state: 'reading', message: 'Looking at the page…', runId });
    await updateBadge();
    const reading = readSheets(site);
    reading.catch(() => {}); // reported when the jobs are checked
    const tab = await siteTab(run);
    if (stale && tab) await chrome.tabs.remove(tab.id);
    await readPages(site, runId, reading, stale ? null : tab);
  },

  /** Shows the page of the run in progress, or starts a run on a page you can see. */
  async open(site) {
    const run = await getRun(site);
    if (!['reading', 'check'].includes(run.state)) return actions.start(site, { visible: true });
    const tab = await siteTab(run);
    if (tab) {
      await chrome.tabs.update(tab.id, { active: true });
      await chrome.windows.update(tab.windowId, { focused: true });
    } else if (run.state === 'check') {
      const created = await chrome.tabs.create({ url: SITES[site].pageUrl(run.url, run.page) });
      await setRun(site, { tabId: created.id });
    }
  },

  /** Only needed after a failed save: tries again without opening the site. */
  async save(site) {
    const { state, jobs } = await getRun(site);
    if (saving.has(site) || !['done', 'problem'].includes(state) || !jobs?.length) return;
    saving.add(site);
    try {
      await setRun(site, { message: 'Saving…' });
      const { jobs: decided, added, tab } = await saveNew(site, jobs);
      const message = added ? `Saved ${added} new jobs to the ${tab} tab.` : 'Nothing new to save.';
      await setRun(site, { state: 'done', jobs: decided, message });
    } catch (e) {
      await setRun(site, { message: `Not saved: ${e.message} Click Try saving again.` });
    } finally {
      saving.delete(site);
    }
  },

  async switch(site, { on }) {
    await setRun(site, { switching: true, switchError: '' });
    try {
      await changeSite(site, { on });
      if (!on && ['reading', 'check'].includes((await getRun(site)).state)) {
        await endRun(site, 'problem', 'Turned off.', { runId: null });
      }
    } catch (e) {
      await setRun(site, { switchError: `Your sheet was not changed: ${e.message}` });
    } finally {
      await setRun(site, { switching: false });
    }
    if (on) tick();
  },

  async interval(site, { hours }) {
    await setRun(site, { switching: true, switchError: '' });
    try {
      await changeSite(site, { hours });
    } catch (e) {
      await setRun(site, { switchError: `Your sheet was not changed: ${e.message}` });
    } finally {
      await setRun(site, { switching: false });
    }
    tick(); // a shorter wait can make the site due at once
  },

  async stop(site) {
    await fail(site, 'Stopped.', { runId: null });
  },
};

/** A run can't continue once this worker has stopped; a waiting check can. */
async function recover() {
  for (const site of Object.keys(SITES)) {
    if ((await getRun(site)).switching) await setRun(site, { switching: false });
    if ((await getRun(site)).state === 'reading') {
      await endRun(site, 'problem', 'Interrupted by a restart.', { runId: null });
    }
  }
  await updateBadge();
}

// On every worker start, since turning the extension off and on fires no startup event.
const recovered = recover();

chrome.runtime.onMessage.addListener(({ action, site, ...options }) => {
  if (!Object.hasOwn(actions, action) || !Object.hasOwn(SITES, site)) return;
  recovered
    .then(() => actions[action](site, options))
    .catch(e => fail(site, e.message))
    .finally(updateBadge);
});

let ticking = false;

/** Starts the sites that are due, one after another. */
async function tick() {
  if (ticking) return;
  ticking = true;
  try {
    await recovered;
    // Without a window there is nowhere to open the page.
    if (!(await chrome.windows.getAll({ windowTypes: ['normal'] })).length) return;
    for (const site of Object.keys(SITES)) {
      const due = await isDue(site).catch(e => {
        console.warn(`schedule of ${site} not read, trying again in a minute: ${e.message}`);
        return false;
      });
      if (due) await actions.start(site).catch(e => fail(site, e.message));
    }
  } finally {
    ticking = false;
    await updateBadge();
  }
}

chrome.alarms.onAlarm.addListener(({ name }) => {
  if (name === ALARM) tick();
});
// Sent by the panel once the Google key works, so the first run doesn't wait for the alarm.
chrome.runtime.onMessage.addListener(({ action, site, change }, _sender, reply) => {
  if (action === 'tick') tick();
  const work = { refresh: refreshAll, change: () => changeSite(site, change) }[action];
  if (!work) return false;
  recovered.then(work).then(() => reply({}), e => reply({ error: e.message }));
  return true; // the reply comes later
});
chrome.alarms.get(ALARM).then(alarm => alarm ?? chrome.alarms.create(ALARM, { periodInMinutes: 1 }));

// Having a listener makes Chrome start this worker, and so restore the badge, when it opens.
chrome.runtime.onStartup.addListener(() => {});
chrome.runtime.onInstalled.addListener(() => {
  chrome.sidePanel.setPanelBehavior({ openPanelOnActionClick: true });
});
