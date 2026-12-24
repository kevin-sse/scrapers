// Reads a page's jobs and marks each one with the help of the sheets.
import { appendRows, readSavedIds, readSite } from './control.js';
import { judge, resolve } from './criteria.js';
import { connect } from './google.js';
import { centralDate } from './rocketship.js';
import { HEADER, rowCells } from './rows.js';
import { loadSettings } from './settings.js';
import { SITES } from './sites.js';
import { isCompanyForm } from './urls.js';

/** `early` also runs while the page is still loading, which a bot check may do forever. */
export async function runInPage(tabId, func, { early = false } = {}) {
  const [frame] = await chrome.scripting.executeScript({ target: { tabId }, func, injectImmediately: early });
  return frame.result;
}

/** {rules, savedIds, sheets, sheet, row}: the ids are a promise, so the page can load meanwhile. */
export async function readSheets(site, access = {}) {
  const settings = await loadSettings();
  if (!settings) throw new Error('Add your Google key in Settings first.');
  const sheets = await connect(settings.account, access);
  const row = await readSite(sheets, settings.jobsSheetId, site);
  const rules = resolve(row.defaultCriteria, row.criteria, SITES[site].OPTION_KEYS);
  const savedIds = readSavedIds(sheets, row.sheet);
  savedIds.catch(() => {}); // reported by whoever awaits it
  return { rules, savedIds, sheets, sheet: row.sheet, row };
}

/** What to do with a job: {state: new | saved | filtered, label, flags}. */
function decide(job, rules, savedIds, today) {
  const { reason, flags } = judge(rules, job, today);
  if (reason) return { state: 'filtered', label: `Filtered out: ${reason}`, flags };
  if (savedIds.has(job.job_id)) return { state: 'saved', label: 'Already saved', flags };
  return { state: 'new', label: flags.length ? `New (${flags.join(', ')})` : 'New', flags };
}

export async function collectPage(site, tabId) {
  const items = await runInPage(tabId, SITES[site].collectJobs);
  return items.map(SITES[site].parseJob).filter(Boolean);
}

/** The jobs, each with its `decision`; `reading` is what readSheets returned. */
export async function decideAll(jobs, reading) {
  const { rules, savedIds: pending } = await reading;
  const savedIds = await pending;
  const today = centralDate(new Date());
  return jobs.map(job => ({ ...job, decision: decide(job, rules, savedIds, today) }));
}

/** Adds the new jobs to today's tab: {jobs, added, tab}, with the added ones marked saved. */
export async function saveNew(site, jobs) {
  // Decided again on fresh ids and criteria, so clicking twice or a day later adds no repeats.
  const reading = await readSheets(site, { write: true });
  const decided = await decideAll(jobs, reading);
  const fresh = decided.filter(j => j.decision.state === 'new');
  const now = new Date();
  const tab = centralDate(now);
  if (!fresh.length) return { jobs: decided, added: 0, tab };
  const rows = await Promise.all(fresh.map(j => rowCells(site, j, j.decision.flags, now)));
  await appendRows(reading.sheets, reading.sheet, tab, HEADER, rows);
  const present = await readSavedIds(reading.sheets, reading.sheet, [tab]);
  const lost = fresh.filter(j => !present.has(j.job_id)).length;
  if (lost) throw new Error(`${lost} of ${fresh.length} jobs did not reach the ${tab} tab.`);
  const saved = { state: 'saved', label: 'New, saved', savedNow: true };
  return {
    jobs: decided.map(j => (fresh.includes(j) ? { ...j, decision: { ...j.decision, ...saved } } : j)),
    added: fresh.length,
    tab,
  };
}

export function summarize(jobs) {
  const own = jobs.filter(j => isCompanyForm(j.job_url)).length;
  const count = state => jobs.filter(j => j.decision?.state === state).length;
  const base = `${jobs.length} jobs, ${own} with a company link.`;
  if (!jobs.some(j => j.decision)) return base;
  return `${base} ${count('new')} new, ${count('saved')} already saved, ${count('filtered')} filtered out.`;
}
