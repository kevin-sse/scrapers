// What the sheets say about a site: its row in the Scrapers tab, and the job ids already saved.
const SCRAPER = 'extension'; // the `scraper` value of rows this extension runs
export const GITHUB_SCRAPER = 'scrapers'; // and of rows read on GitHub
export const DEFAULT_ROW = '_default';
const HOUR_MS = 3_600_000;
const DEFAULT_INTERVAL_H = 6; // same as the scrapers' default
const DATE_TAB = /^\d{4}-\d{2}-\d{2}$/;

export function sheetId(url) {
  const text = (url ?? '').trim();
  return /\/d\/([^/]+)/.exec(text)?.[1] ?? text;
}

const headerOf = row => (row ?? []).map(h => h.trim().toLowerCase());

function columnLetters(index) {
  let letters = '';
  for (let n = index + 1; n > 0; n = Math.floor((n - 1) / 26)) {
    letters = String.fromCharCode(65 + ((n - 1) % 26)) + letters;
  }
  return letters;
}

export async function readGrid(sheets, jobsSheetId) {
  return (await sheets.get(jobsSheetId, ["'Scrapers'"]))[0];
}

export const readSite = async (sheets, jobsSheetId, site) =>
  siteFrom(await readGrid(sheets, jobsSheetId), site);

export const hasSite = (grid, site) =>
  grid.slice(1).some(r => (r[headerOf(grid[0]).indexOf('site')] ?? '').trim() === site);

/** Rows run by the other scrapers; `editable` ones can be changed in the panel. */
export function otherSites(grid) {
  const header = headerOf(grid[0]);
  const cell = (row, name) => (row[header.indexOf(name)] ?? '').trim();
  return grid
    .slice(1)
    .filter(r => cell(r, 'site') && ![SCRAPER, '', 'merger'].includes(cell(r, 'scraper')) && cell(r, 'site') !== 'discovery')
    .map(r => ({
      site: cell(r, 'site'),
      enabled: isOn(cell(r, 'enabled')),
      status: cell(r, 'status'),
      lastRunAt: cell(r, 'last_run_at'),
      counts: cell(r, 'last_counts'),
      error: cell(r, 'last_error'),
      searches: cell(r, 'searches'),
      criteria: cell(r, 'criteria'),
      intervalMs: intervalOf(cell(r, 'interval_hours')),
      nextRunAt: Date.parse(cell(r, 'next_run_at')) || (Date.parse(cell(r, 'last_run_at')) || 0) + intervalOf(cell(r, 'interval_hours')),
      editable: cell(r, 'scraper') === GITHUB_SCRAPER,
    }));
}

/** What a change in the panel needs to know of a row: {site, scraper, criteria, defaultCriteria, lastRunAt}. */
export function rowOf(grid, site) {
  const header = headerOf(grid[0]);
  const row = grid.slice(1).find(r => (r[header.indexOf('site')] ?? '').trim() === site);
  if (!row) throw new Error(`The Scrapers tab has no "${site}" row.`);
  const cell = name => (row[header.indexOf(name)] ?? '').trim();
  return {
    site,
    scraper: cell('scraper'),
    criteria: cell('criteria'),
    defaultCriteria: defaultCriteria(grid),
    lastRunAt: Date.parse(cell('last_run_at')) || null,
  };
}

/** Adds a turned-off row for a new site; its jobs go to the same sheet as the other extension rows. */
export async function addSite(sheets, jobsSheetId, site, intervalHours) {
  const grid = await readGrid(sheets, jobsSheetId);
  if (hasSite(grid, site)) return;
  const header = headerOf(grid[0]);
  const at = name => header.indexOf(name);
  const own = grid.slice(1).find(r => (r[at('scraper')] ?? '').trim() === SCRAPER && sheetId(r[at('sheet')]));
  if (!own) throw new Error('The Scrapers tab has no extension row to take the sheet link from.');
  const cells = { site, scraper: SCRAPER, enabled: 'FALSE', interval_hours: String(intervalHours), sheet: own[at('sheet')], status: 'disabled' };
  await sheets.append(jobsSheetId, 'Scrapers', [header.map((name, i) => (at(name) === i ? (cells[name] ?? '') : ''))]);
}

const intervalOf = text => (Number(text) > 0 ? Number(text) : DEFAULT_INTERVAL_H) * HOUR_MS;
const isOn = value => ['true', 'yes', '1', 'on'].includes(value.trim().toLowerCase());

/** The criteria every site starts from. */
export function defaultCriteria(grid) {
  const header = headerOf(grid[0]);
  const row = grid.slice(1).find(r => (r[header.indexOf('site')] ?? '').trim() === DEFAULT_ROW);
  return row?.[header.indexOf('criteria')] ?? '';
}

/** What one site's row says; `own` means this extension runs it, `active` that it also does so by itself. */
export function siteFrom(grid, site) {
  const header = headerOf(grid[0]);
  const cell = (row, name) => row[header.indexOf(name)] ?? '';
  const find = name => grid.slice(1).find(r => cell(r, 'site').trim() === name);
  const row = find(site);
  if (!row) throw new Error(`The Scrapers tab has no "${site}" row.`);
  const sheet = sheetId(cell(row, 'sheet'));
  if (!sheet) throw new Error(`The "${site}" row has no sheet link.`);
  const intervalMs = intervalOf(cell(row, 'interval_hours'));
  const time = name => Date.parse(cell(row, name).trim()) || null;
  const enabled = isOn(cell(row, 'enabled'));
  const own = cell(row, 'scraper').trim() === SCRAPER;
  return {
    defaultCriteria: defaultCriteria(grid),
    criteria: cell(row, 'criteria'),
    sheet,
    own,
    active: enabled && own,
    intervalMs,
    lastRunAt: time('last_run_at'),
    startedAt: time('last_started_at'),
    status: cell(row, 'status').trim(),
    counts: cell(row, 'last_counts').trim(),
    error: cell(row, 'last_error').trim(),
    nextRunAt: time('next_run_at') ?? (time('last_run_at') ?? 0) + intervalMs,
  };
}

/** Every job_id in the scraper sheet's date tabs, or in the given ones. */
export async function readSavedIds(sheets, id, only = null) {
  const tabs = only ?? (await sheets.tabs(id)).filter(t => DATE_TAB.test(t));
  const headers = await sheets.get(id, tabs.map(t => `'${t}'!1:1`));
  const ranges = tabs.flatMap((t, i) => {
    const col = headerOf(headers[i][0]).indexOf('job_id');
    return col < 0 ? [] : [`'${t}'!${columnLetters(col)}2:${columnLetters(col)}`];
  });
  const columns = await sheets.get(id, ranges);
  return new Set(columns.flat().map(r => (r[0] ?? '').trim()).filter(Boolean));
}

/** Adds rows (cells by header name) to a date tab, creating the tab if needed. */
export async function appendRows(sheets, id, tab, header, rows) {
  if (!(await sheets.tabs(id)).includes(tab)) {
    try {
      await sheets.addTab(id, tab, header);
    } catch (e) {
      // The scrapers may have added it a moment ago.
      if (!(await sheets.tabs(id)).includes(tab)) throw e;
    }
  }
  const [grid] = await sheets.get(id, [`'${tab}'!1:1`]);
  const columns = headerOf(grid[0]);
  const missing = header.filter(name => !columns.includes(name));
  if (missing.length) throw new Error(`The ${tab} tab has no column ${missing.join(', ')}.`);
  // The leftmost column wins when a name appears twice, as in the scrapers.
  const values = rows.map(cells =>
    columns.map((name, i) => (columns.indexOf(name) === i ? (cells[name] ?? '') : '')),
  );
  await sheets.append(id, tab, values);
}

/** Writes cells of the site's row, found again first in case the tab was sorted; false if `owner` no longer runs it. */
export async function writeStatus(sheets, jobsSheetId, site, cells, option = 'RAW', owner = SCRAPER) {
  const [grid] = await sheets.get(jobsSheetId, ["'Scrapers'"]);
  const header = headerOf(grid[0]);
  const at = grid.findIndex((r, i) => i > 0 && (r[header.indexOf('site')] ?? '').trim() === site);
  // Another scraper may own the row now; its status is not ours to write.
  if (at < 0 || (grid[at][header.indexOf('scraper')] ?? '').trim() !== owner) return false;
  const known = Object.entries(cells).filter(([name]) => header.includes(name));
  await sheets.update(
    jobsSheetId,
    known.map(([name, value]) => [`'Scrapers'!${columnLetters(header.indexOf(name))}${at + 1}`, value]),
    option,
  );
  return true;
}
