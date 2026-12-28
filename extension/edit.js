// Turns a change made in the panel into cells of a site's row in the Scrapers tab.
import { parseCell, resolve } from './criteria.js';
import { DEFAULT_ROW } from './control.js';
import { stamp } from './rows.js';
import { searchesIn, withSearches } from './searches.js';

export const INTERVALS_H = [1, 3, 6, 12, 24, 168]; // the choices in the panel; the sheet takes any number
const HOUR_MS = 3_600_000;
const TITLE_KEYS = ['title_include', 'title_exclude'];

/** Trimmed, without blanks and repeats. */
export function cleanTitles(titles) {
  const byText = new Map(titles.map(t => t.trim()).filter(Boolean).map(t => [t.toLowerCase(), t]));
  return [...byText.values()];
}

/** The criteria cell with these title lists; null for a list goes back to the default one. */
function withTitles({ site, criteria, defaultCriteria }, titles) {
  const cell = parseCell(criteria, 'criteria');
  for (const key of TITLE_KEYS.filter(k => Object.hasOwn(titles, k))) {
    if (titles[key]) cell[key] = cleanTitles(titles[key]);
    else delete cell[key];
  }
  if (cell.title_include && !cell.title_include.length) throw new Error('Keep at least one title you want.');
  const isDefault = site === DEFAULT_ROW;
  const text = !Object.keys(cell).length ? '' : JSON.stringify(cell, null, isDefault ? 1 : 0);
  // A mistake would stop the site, or every site, so it never reaches the sheet.
  resolve(isDefault ? text : defaultCriteria, isDefault ? '' : text);
  return text;
}

/**
 * Cells for one change: {on}, {hours}, {add: address}, {remove: address} or {titles}.
 * `row` is {site, criteria, defaultCriteria, lastRunAt} as the sheet has it now.
 */
export function cellsFor(row, { on, hours, add, remove, titles }) {
  if (on !== undefined) {
    return on ? { enabled: 'TRUE', status: '' } : { enabled: 'FALSE', status: 'disabled', last_error: '' };
  }
  if (hours !== undefined) {
    if (!INTERVALS_H.includes(hours)) throw new Error(`${hours} hours is not one of the choices.`);
    return {
      interval_hours: String(hours),
      // The next run moves too. The leading ' keeps the time as text, as in every other row.
      next_run_at: row.lastRunAt ? `'${stamp(new Date(row.lastRunAt + hours * HOUR_MS))}` : '',
    };
  }
  if (titles) return { criteria: withTitles(row, titles) };
  const searches = searchesIn(row.criteria);
  if (add) {
    if (searches.includes(add)) throw new Error('This search is already in the list.');
    return { criteria: withSearches(row.criteria, [...searches, add]) };
  }
  return { criteria: withSearches(row.criteria, searches.filter(url => url !== remove)) };
}
