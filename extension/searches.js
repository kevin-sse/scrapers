// The search you recorded for each site: the address its pages open with from then on.
const keyOf = site => `search:${site}`;

/** {url, recordedAt}, or undefined when nothing was recorded. */
export async function getSearch(site) {
  return (await chrome.storage.local.get(keyOf(site)))[keyOf(site)];
}

export const saveSearch = (site, url) =>
  chrome.storage.local.set({ [keyOf(site)]: { url, recordedAt: Date.now() } });
