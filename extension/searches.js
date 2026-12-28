// The search each site opens: `source.url` of its criteria cell in the Scrapers tab, so every browser shares it.
import { parseCell } from './criteria.js';

/** The recorded address, or undefined: none yet, or a cell that needs a fix. */
export function searchIn(criteria) {
  try {
    return parseCell(criteria, 'criteria').source?.url;
  } catch {
    return undefined;
  }
}

/** The criteria cell with this search in it; everything else in the cell stays. */
export function withSearch(criteria, url) {
  const own = parseCell(criteria, 'criteria');
  return JSON.stringify({ ...own, source: { ...own.source, url } });
}

// Kept in this browser only: sites still being added, and recordings from before 0.19.
const keyOf = site => `search:${site}`;

export async function getSearch(site) {
  return (await chrome.storage.local.get(keyOf(site)))[keyOf(site)];
}

export const saveSearch = (site, url) =>
  chrome.storage.local.set({ [keyOf(site)]: { url, recordedAt: Date.now() } });

export const dropSearch = site => chrome.storage.local.remove(keyOf(site));
