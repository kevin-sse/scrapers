// What the sheets say about a site: its row in the Scrapers tab, and the job ids already saved.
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

/** {defaultCriteria, criteria, sheet} for one site. */
export async function readSite(sheets, jobsSheetId, site) {
  const [grid] = await sheets.get(jobsSheetId, ["'Scrapers'"]);
  const header = headerOf(grid[0]);
  const cell = (row, name) => row[header.indexOf(name)] ?? '';
  const find = name => grid.slice(1).find(r => cell(r, 'site').trim() === name);
  const row = find(site);
  if (!row) throw new Error(`The Scrapers tab has no "${site}" row.`);
  const sheet = sheetId(cell(row, 'sheet'));
  if (!sheet) throw new Error(`The "${site}" row has no sheet link.`);
  const defaults = find('_default');
  return {
    defaultCriteria: defaults ? cell(defaults, 'criteria') : '',
    criteria: cell(row, 'criteria'),
    sheet,
  };
}

/** Every job_id in the scraper sheet's date tabs. */
export async function readSavedIds(sheets, id) {
  const tabs = (await sheets.tabs(id)).filter(t => DATE_TAB.test(t));
  const headers = await sheets.get(id, tabs.map(t => `'${t}'!1:1`));
  const ranges = tabs.flatMap((t, i) => {
    const col = headerOf(headers[i][0]).indexOf('job_id');
    return col < 0 ? [] : [`'${t}'!${columnLetters(col)}2:${columnLetters(col)}`];
  });
  const columns = await sheets.get(id, ranges);
  return new Set(columns.flat().map(r => (r[0] ?? '').trim()).filter(Boolean));
}
