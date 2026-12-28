// When a site runs next, and the status cells of its row in the Jobs sheet's Scrapers tab.
import { addSite, defaultCriteria, hasSite, otherSites, readGrid, readSite, siteFrom, writeStatus } from './control.js';
import { connect } from './google.js';
import { stamp } from './rows.js';
import { getRun, setRun } from './runs.js';
import { loadSettings } from './settings.js';
import { dropSearch, getSearch, searchIn, withSearch } from './searches.js';
import { SITES } from './sites.js';

export const INTERVALS_H = [1, 6, 24, 168]; // the choices in the panel; the sheet takes any number
const HOUR_MS = 3_600_000;
const REFRESH_MS = 10 * 60_000; // how soon an edit in the Scrapers tab is noticed
const RESTART_GAP_MS = 5 * 60_000; // so a run that keeps getting cut off can't hammer the site
const BUSY_MS = 15 * 60_000; // how long a run started in another browser may take
const SAME_START_MS = 60_000;
const ERROR_LIMIT = 300;
const SPREAD = 0.2; // each wait is the interval, give or take this share

/** Keeps what the row says; `active` means the extension runs and saves the site by itself. */
export function noteRow(site, { sheet, defaultCriteria: _, ...row }) {
  return setRun(site, { schedule: { ...row, readAt: Date.now() } });
}

/** Tries to write the cells that are still waiting; they stay waiting if that fails. */
async function flush(site) {
  const { pending } = await getRun(site);
  if (!pending) return;
  const { account, jobsSheetId } = await loadSettings();
  await writeStatus(await connect(account, { write: true }), jobsSheetId, site, pending);
  await setRun(site, { pending: null });
}

async function report(site, cells) {
  const { schedule, pending } = await getRun(site);
  if (!schedule?.own) return;
  await setRun(site, { pending: { ...pending, ...cells } });
  await flush(site).catch(e => console.warn(`status of ${site} not written yet: ${e.message}`));
}

/** Tells the other browsers that this one is reading the site now. */
export const reportStart = site => report(site, { last_started_at: stamp(new Date()) });

export const reportCheck = site => report(site, { status: 'needs_check', last_error: '' });

/** Reports a finished run and sets the next one; `cells` adds last_tab and last_counts. */
export async function reportEnd(site, status, error = '', cells = {}) {
  const { schedule } = await getRun(site);
  if (!schedule?.own) return;
  const now = Date.now();
  const ran = { ...cells, last_error: error.slice(0, ERROR_LIMIT), last_run_at: stamp(new Date(now)) };
  // Turned off, a run by hand shows its result but plans no next one.
  if (!schedule.active) return report(site, { ...ran, status: 'disabled' });
  const vary = 1 - SPREAD + Math.random() * 2 * SPREAD;
  const nextRunAt = Math.round(now + schedule.intervalMs * vary);
  await setRun(site, { schedule: { ...schedule, nextRunAt } });
  await report(site, {
    ...ran,
    status,
    next_run_at: stamp(new Date(nextRunAt)),
  });
}

/** Changes cells of the site's row, then reads the row back; `cellsFrom` gets the row as it is now. */
async function editRow(site, cellsFrom) {
  const settings = await loadSettings();
  if (!settings) throw new Error('Add your Google key in Settings first.');
  await registerSite(site);
  const sheets = await connect(settings.account, { write: true });
  const { pending } = await getRun(site);
  if (pending) await writeStatus(sheets, settings.jobsSheetId, site, pending);
  const cells = cellsFrom(await readSite(sheets, settings.jobsSheetId, site));
  // USER_ENTERED, so TRUE and FALSE stay real checkbox values and hours stay numbers.
  if (!(await writeStatus(sheets, settings.jobsSheetId, site, cells, 'USER_ENTERED'))) {
    throw new Error('In the Scrapers tab, this row belongs to another scraper.');
  }
  await setRun(site, { pending: null });
  await noteRow(site, await readSite(sheets, settings.jobsSheetId, site));
}

/** The switch in the panel. */
export const setEnabled = (site, on) =>
  editRow(site, () => (on ? { enabled: 'TRUE', status: '' } : { enabled: 'FALSE', status: 'disabled', last_error: '' }));

/** The "Check every" menu: the next run moves too, counted from the last one. */
export async function setIntervalHours(site, hours) {
  if (!INTERVALS_H.includes(hours)) throw new Error(`${hours} hours is not one of the choices.`);
  await editRow(site, ({ lastRunAt }) => ({
    interval_hours: String(hours),
    // The leading ' keeps the time as text, as in every other row.
    next_run_at: lastRunAt ? `'${stamp(new Date(lastRunAt + hours * HOUR_MS))}` : '',
  }));
}

/** Record: the search goes in the site's criteria cell, where every browser reads it. */
export async function setSearch(site, url) {
  await editRow(site, ({ criteria }) => ({ criteria: withSearch(criteria, url) }));
  await dropSearch(site);
}

/** Moves a search recorded before 0.19 to the sheet, unless the sheet has one already. */
async function moveSearch(site, criteria) {
  const old = await getSearch(site);
  if (!old) return;
  if (searchIn(criteria)) await dropSearch(site);
  else await setSearch(site, old.url);
}

/** Gives a site without a row in the Scrapers tab its own, turned off. */
export async function registerSite(site) {
  if (!(await getRun(site)).schedule?.missing) return;
  const settings = await loadSettings();
  if (!settings) return;
  const sheets = await connect(settings.account, { write: true });
  await addSite(sheets, settings.jobsSheetId, site, SITES[site].INTERVAL_HOURS);
  await noteRow(site, await readSite(sheets, settings.jobsSheetId, site));
}

/** Reads every row again, so the panel shows edits made in the sheet. */
export async function refreshAll() {
  const settings = await loadSettings();
  if (!settings) throw new Error('Add your Google key in Settings first.');
  const grid = await readGrid(await connect(settings.account), settings.jobsSheetId);
  await chrome.storage.local.set({ others: otherSites(grid), defaultCriteria: defaultCriteria(grid), syncedAt: Date.now() });
  for (const site of Object.keys(SITES)) {
    const { pending } = await getRun(site);
    if (!hasSite(grid, site)) {
      await setRun(site, { schedule: { active: false, missing: true, readAt: Date.now() } });
    } else if (!pending) {
      const row = siteFrom(grid, site);
      await noteRow(site, row);
      if (row.own) await moveSearch(site, row.criteria).catch(e => console.warn(`search of ${site} not moved yet: ${e.message}`));
    }
  }
}

/** Another browser started this site and has not reported back yet. */
function busyElsewhere({ schedule, startedAt = 0 }) {
  const { startedAt: started, lastRunAt, status, intervalMs } = schedule ?? {};
  if (!started || started <= (lastRunAt ?? 0) || Math.abs(started - startedAt) < SAME_START_MS) return false;
  // A bot check there waits for you, so give it as long as a whole interval.
  return Date.now() - started < (status === 'needs_check' ? Math.max(intervalMs, BUSY_MS) : BUSY_MS);
}

/** Whether this browser starts due sites by itself. Kept here, not in the sheet, so each browser has its own. */
export const runsHere = async () => (await chrome.storage.local.get('runsHere')).runsHere ?? true;
export const setRunsHere = on => chrome.storage.local.set({ runsHere: on });

/** True when the site should start now. Throws when the sheet can't be read. */
export async function isDue(site) {
  const settings = await loadSettings();
  let run = await getRun(site);
  if (!settings || ['reading', 'check'].includes(run.state)) return false;
  // Until these are written, the sheet still shows the old next_run_at.
  await flush(site);
  const here = await runsHere();
  const due = () => here && run.schedule?.active && Date.now() >= run.schedule.nextRunAt;
  if (due() || Date.now() - (run.schedule?.readAt ?? 0) >= REFRESH_MS) {
    await refreshAll();
    run = await getRun(site);
  }
  return due() && !busyElsewhere(run) && Date.now() - (run.startedAt ?? 0) >= RESTART_GAP_MS;
}
