import { classify, collectFacts } from './analyze.js';
import { collectPage, decideAll, readSheets, runInPage, summarize } from './reader.js';
import { endRun, getRun, setRun } from './runs.js';
import { SITES } from './sites.js';

// Each poll calls a Chrome API, which also keeps Chrome from stopping this worker mid-run.
const POLL_MS = 500;
const LOAD_LIMIT_MS = 60_000;
const CHECK_GRACE_MS = 15_000; // some checks clear by themselves
const UNKNOWN_GRACE_MS = 6_000;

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

/** Watches the tab until it is clear what the page is. Only looks; never reloads or clicks. */
async function follow(site, runId, tabId, checkGraceMs, reading) {
  const deadline = Date.now() + LOAD_LIMIT_MS;
  let checkSince = null;
  let unknownSince = null;
  while (Date.now() < deadline) {
    if ((await getRun(site)).runId !== runId) return;
    const tab = await chrome.tabs.get(tabId).catch(() => null);
    if (!tab) return endRun(site, 'problem', 'The page was closed before it was read.');
    // Fails while the page is changing; the next poll tries again.
    const facts = tab.status === 'complete' && (await runInPage(tabId, collectFacts).catch(() => null));
    if (facts) {
      const { kind, message } = classify(facts);
      if (facts.nextDataJobs > 0 && kind === 'jobs') return finish(site, runId, tabId, reading);
      if (kind === 'jobs' || kind === 'blocked') return endRun(site, 'problem', message);
      if (kind === 'check') {
        checkSince ??= Date.now();
        unknownSince = null;
        if ((await getRun(site)).sawCheck !== 'you') await setRun(site, { sawCheck: 'auto' });
        if (Date.now() - checkSince >= checkGraceMs) {
          const text = checkGraceMs
            ? 'Bot check. Open the page, pass it, then click Resume.'
            : 'Still a bot check. Pass it in the page, then click Resume.';
          await setRun(site, { state: 'check', message: text, sawCheck: 'you' });
          return;
        }
      } else {
        unknownSince ??= Date.now();
        if (Date.now() - unknownSince >= UNKNOWN_GRACE_MS) return endRun(site, 'problem', message);
      }
    }
    await sleep(POLL_MS);
  }
  return endRun(site, 'problem', 'The page did not load within a minute.');
}

async function finish(site, runId, tabId, reading) {
  const jobs = await collectPage(site, tabId);
  await setRun(site, { message: 'Checking the jobs against your sheets…' });
  const decided = await decideAll(jobs, reading);
  if ((await getRun(site)).runId !== runId) return;
  await endRun(site, 'done', summarize(decided), { jobs: decided });
  const tab = await chrome.tabs.get(tabId).catch(() => null);
  // Left open if you are looking at it.
  if (tab && !tab.active) await chrome.tabs.remove(tabId);
}

async function openAndFollow(site, runId, url, reading) {
  const tab = await chrome.tabs.create({ url, active: false });
  await setRun(site, { tabId: tab.id });
  await follow(site, runId, tab.id, CHECK_GRACE_MS, reading);
}

const actions = {
  async start(site) {
    if (['reading', 'check'].includes((await getRun(site)).state)) return;
    const runId = crypto.randomUUID();
    const begin = { state: 'reading', message: 'Reading your sheets…', runId, sawCheck: 'none' };
    await setRun(site, { ...begin, tabId: null, jobs: [] });
    const reading = await readSheets(site);
    if ((await getRun(site)).runId !== runId) return;
    const url = reading.rules.source.url ?? SITES[site].START_URL;
    await setRun(site, { url, message: 'Reading page 1…' });
    await openAndFollow(site, runId, url, reading);
  },

  async resume(site) {
    const run = await getRun(site);
    if (run.state !== 'check') return;
    const runId = crypto.randomUUID();
    await setRun(site, { state: 'reading', message: 'Reading page 1…', runId });
    await updateBadge();
    const reading = readSheets(site);
    reading.catch(() => {}); // reported when the jobs are checked
    const tab = await siteTab(run);
    if (tab) await follow(site, runId, tab.id, 0, reading);
    else await openAndFollow(site, runId, run.url, reading);
  },

  async open(site) {
    const run = await getRun(site);
    const tab = await siteTab(run);
    if (tab) {
      await chrome.tabs.update(tab.id, { active: true });
      await chrome.windows.update(tab.windowId, { focused: true });
    } else if (run.url) {
      const created = await chrome.tabs.create({ url: run.url });
      await setRun(site, { tabId: created.id });
    }
  },

  async stop(site) {
    await endRun(site, 'problem', 'Stopped.', { runId: null });
  },
};

/** A run can't continue once this worker has stopped; a waiting check can. */
async function recover() {
  for (const site of Object.keys(SITES)) {
    if ((await getRun(site)).state === 'reading') {
      await endRun(site, 'problem', 'Interrupted by a restart.', { runId: null });
    }
  }
  await updateBadge();
}

// On every worker start, since turning the extension off and on fires no startup event.
const recovered = recover();

chrome.runtime.onMessage.addListener(({ action, site }) => {
  if (!Object.hasOwn(actions, action) || !Object.hasOwn(SITES, site)) return;
  recovered
    .then(() => actions[action](site))
    .catch(e => endRun(site, 'problem', e.message))
    .finally(updateBadge);
});

// Having a listener makes Chrome start this worker, and so restore the badge, when it opens.
chrome.runtime.onStartup.addListener(() => {});
chrome.runtime.onInstalled.addListener(() => {
  chrome.sidePanel.setPanelBehavior({ openPanelOnActionClick: true });
});
