// The searches each site opens: `source.url` of its criteria cell in the Scrapers tab, so every browser shares it.
import { parseCell } from './criteria.js';

/** `source.url` is one address or a list of them. */
export const addressesOf = source => [source?.url ?? []].flat().filter(Boolean);

/** The recorded addresses; empty when there are none yet, or the cell needs a fix. */
export function searchesIn(criteria) {
  try {
    return addressesOf(parseCell(criteria, 'criteria').source);
  } catch {
    return [];
  }
}

/** The criteria cell with these searches in it; everything else in the cell stays. */
export function withSearches(criteria, urls) {
  const { source: { url: _, ...source } = {}, ...own } = parseCell(criteria, 'criteria');
  if (urls.length) source.url = urls.length === 1 ? urls[0] : urls;
  if (Object.keys(source).length) own.source = source;
  return Object.keys(own).length ? JSON.stringify(own) : '';
}

// Kept in this browser only: sites still being added, and recordings from before 0.19.
const keyOf = site => `search:${site}`;

export async function getSearch(site) {
  return (await chrome.storage.local.get(keyOf(site)))[keyOf(site)];
}

export const saveSearch = (site, url) =>
  chrome.storage.local.set({ [keyOf(site)]: { url, recordedAt: Date.now() } });

export const dropSearch = site => chrome.storage.local.remove(keyOf(site));
