// Reads a page's jobs and marks each one with the help of the sheets.
import { readSavedIds, readSite } from './control.js';
import { judge, resolve } from './criteria.js';
import { connect } from './google.js';
import { centralDate } from './rocketship.js';
import { loadSettings } from './settings.js';
import { SITES } from './sites.js';
import { isCompanyForm } from './urls.js';

export async function runInPage(tabId, func) {
  const [frame] = await chrome.scripting.executeScript({ target: { tabId }, func });
  return frame.result;
}

/** {rules, savedIds}: the ids are a promise, so the page can load meanwhile. */
export async function readSheets(site) {
  const settings = await loadSettings();
  if (!settings) throw new Error('Add your Google key in Settings first.');
  const sheets = await connect(settings.account);
  const row = await readSite(sheets, settings.jobsSheetId, site);
  const rules = resolve(row.defaultCriteria, row.criteria, SITES[site].OPTION_KEYS);
  const savedIds = readSavedIds(sheets, row.sheet);
  savedIds.catch(() => {}); // reported by whoever awaits it
  return { rules, savedIds };
}

/** What to do with a job: {state: new | saved | filtered, label}. */
function decide(job, rules, savedIds, today) {
  const { reason, flags } = judge(rules, job, today);
  if (reason) return { state: 'filtered', label: `Filtered out: ${reason}` };
  if (savedIds.has(job.job_id)) return { state: 'saved', label: 'Already saved' };
  return { state: 'new', label: flags.length ? `New (${flags.join(', ')})` : 'New' };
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

export function summarize(jobs) {
  const own = jobs.filter(j => isCompanyForm(j.job_url)).length;
  const count = state => jobs.filter(j => j.decision?.state === state).length;
  const base = `${jobs.length} jobs, ${own} with a company link.`;
  if (!jobs.some(j => j.decision)) return base;
  return `${base} ${count('new')} new, ${count('saved')} already saved, ${count('filtered')} filtered out.`;
}
