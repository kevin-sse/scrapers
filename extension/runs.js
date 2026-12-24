// Each site's run, kept in chrome.storage so it outlives the worker and Chrome itself.
const HISTORY_LIMIT = 50;

/**
 * {state, message, runId, tabId, url, page, maxPages, readAt, jobs, sawCheck, finishedAt, history}
 * and, for automatic runs, startedAt, schedule and pending (schedule.js), seen and criteriaKey
 * (background.js), visible, switching and switchError.
 * state: idle | reading | check | problem | done
 */
export async function getRun(site) {
  const key = `run:${site}`;
  return (await chrome.storage.local.get(key))[key] ?? { state: 'idle', message: '', history: [] };
}

let last = Promise.resolve();

/** One change at a time: two at once would each write back what the other had just replaced. */
export function setRun(site, patch) {
  const change = last.then(async () => {
    const run = { ...(await getRun(site)), ...patch };
    await chrome.storage.local.set({ [`run:${site}`]: run });
    return run;
  });
  last = change.catch(() => {});
  return change;
}

/** Ends a run and notes whether a bot check came up: none, auto (cleared itself) or you. */
export async function endRun(site, state, message, extra = {}) {
  const run = await getRun(site);
  const finishedAt = new Date().toISOString();
  const entry = { at: finishedAt, result: state, message, check: run.sawCheck ?? 'none' };
  const history = [entry, ...run.history].slice(0, HISTORY_LIMIT);
  await setRun(site, { ...extra, state, message, finishedAt, history });
}
