// When a site runs next, and the status cells of its row in the Jobs sheet's Scrapers tab.
import { readSite, writeStatus } from './control.js';
import { connect } from './google.js';
import { stamp } from './rows.js';
import { getRun, setRun } from './runs.js';
import { loadSettings } from './settings.js';

const REFRESH_MS = 10 * 60_000; // how soon an edit in the Scrapers tab is noticed
const RESTART_GAP_MS = 5 * 60_000; // so a run that keeps getting cut off can't hammer the site
const ERROR_LIMIT = 300;
const TEST_INTERVAL_MS = 5 * 60_000;
const TEST_RUNS = 3; // then back to the normal interval, so a test can't be left on

/** Keeps what the row says; `active` means the extension runs and saves the site by itself. */
export function noteRow(site, { active, intervalMs, nextRunAt }) {
  return setRun(site, { schedule: { active, intervalMs, nextRunAt, readAt: Date.now() } });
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
  if (!schedule?.active) return;
  await setRun(site, { pending: { ...pending, ...cells } });
  await flush(site).catch(e => console.warn(`status of ${site} not written yet: ${e.message}`));
}

export const reportCheck = site => report(site, { status: 'needs_check', last_error: '' });

/** Reports a finished run and sets the next one; `cells` adds last_tab and last_counts. */
export async function reportEnd(site, status, error = '', cells = {}) {
  const { schedule, testRuns = 0 } = await getRun(site);
  if (!schedule?.active) return;
  const now = Date.now();
  const testsLeft = Math.max(0, testRuns - 1);
  const nextRunAt = now + (testsLeft ? TEST_INTERVAL_MS : schedule.intervalMs);
  await setRun(site, { testRuns: testsLeft, schedule: { ...schedule, nextRunAt } });
  await report(site, {
    ...cells,
    status,
    last_error: error.slice(0, ERROR_LIMIT),
    last_run_at: stamp(new Date(now)),
    next_run_at: stamp(new Date(nextRunAt)),
  });
}

async function moveNextRun(site, testRuns, nextRunAt) {
  const { schedule } = await getRun(site);
  await setRun(site, { testRuns, schedule: { ...schedule, nextRunAt } });
  await report(site, { next_run_at: stamp(new Date(nextRunAt)) });
}

/** The next few runs come minutes apart, to try the timer. */
export async function startTest(site) {
  const { schedule } = await getRun(site);
  if (schedule?.active) await moveNextRun(site, TEST_RUNS, Date.now() + TEST_INTERVAL_MS);
}

/** Back to the normal interval, counted from the last run. */
export async function endTest(site) {
  const { schedule, testRuns, finishedAt } = await getRun(site);
  if (!schedule?.active || !testRuns) return;
  await moveNextRun(site, 0, Date.parse(finishedAt) + schedule.intervalMs);
}

/** True when the site should start now. Throws when the sheet can't be read. */
export async function isDue(site) {
  const settings = await loadSettings();
  let run = await getRun(site);
  if (!settings || ['reading', 'check'].includes(run.state)) return false;
  // Until these are written, the sheet still shows the old next_run_at.
  await flush(site);
  const due = () => run.schedule?.active && Date.now() >= run.schedule.nextRunAt;
  if (due() || Date.now() - (run.schedule?.readAt ?? 0) >= REFRESH_MS) {
    const sheets = await connect(settings.account);
    run = await noteRow(site, await readSite(sheets, settings.jobsSheetId, site));
  }
  return due() && Date.now() - (run.startedAt ?? 0) >= RESTART_GAP_MS;
}
