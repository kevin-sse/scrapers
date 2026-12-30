// Same rules as src/scrapers/core/urls.py; tests/rocketship.test.js compares the two.
import hosts from './hosts.js';

const TRACKING = new Set(['gh_src', 'lever-source', 'source', 'src', 'ref', 'trk', 'refid', 'trackingid']);
const onAny = (host, hosts) => hosts.some(h => host === h || host.endsWith(`.${h}`));

function decode(text) {
  const spaced = text.replaceAll('+', ' ');
  try {
    return decodeURIComponent(spaced);
  } catch {
    return spaced;
  }
}

const encode = text =>
  encodeURIComponent(text)
    .replace(/[!'()*]/g, c => `%${c.charCodeAt(0).toString(16).toUpperCase()}`)
    .replaceAll('%20', '+');

// Split by hand: `new URL()` adds a slash to bare hosts, which would differ from the sheet's links.
function split(url) {
  const m = /^(https?):\/\/([^/?#\s]+)([^?#]*)(?:\?([^#]*))?/i.exec(String(url ?? '').trim());
  if (!m) return null;
  const query = (m[4] ?? '').split('&').filter(Boolean).map(pair => {
    const at = pair.indexOf('=');
    return at < 0 ? [decode(pair), ''] : [decode(pair.slice(0, at)), decode(pair.slice(at + 1))];
  });
  return { scheme: m[1].toLowerCase(), host: m[2], path: m[3], query };
}

/** The link without tracking parameters or fragment; null if it isn't http(s). */
export function clean(url) {
  const parts = split(url);
  if (!parts) return null;
  const greenhouse = parts.host.toLowerCase().endsWith('greenhouse.io');
  const query = parts.query
    .filter(([k]) => {
      const name = k.toLowerCase();
      return !(name.startsWith('utm_') || TRACKING.has(name) || (greenhouse && name === 'gh_jid'));
    })
    .map(([k, v]) => `${encode(k)}=${encode(v)}`)
    .join('&');
  return `${parts.scheme}://${parts.host}${parts.path}${query ? `?${query}` : ''}`;
}

/** True when the link is the company's own posting, not another job board's page. */
export function isCompanyForm(url) {
  const parts = split(clean(url));
  if (!parts) return false;
  if (parts.query.some(([k, v]) => k === 'gh_jid' && /^\d+$/.test(v))) return true;
  const host = parts.host.toLowerCase().replace(/^www\./, '');
  return !onAny(host, hosts.jobBoards);
}

/** The link, cleaned, when it can be a company's own website; else ''. */
export function companySite(url) {
  const link = clean(url);
  const host = split(link)?.host.toLowerCase().replace(/^www\./, '') ?? '';
  return host.includes('.') && !onAny(host, hosts.notCompany) ? link : '';
}
