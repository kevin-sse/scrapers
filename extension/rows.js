// A job as a sheet row: same as src/scrapers/core/job.py, cells.py, clock.py and desc_sig.py.
import { plainText } from './criteria.js';

export const HEADER = [
  'job_id', 'scraped_at', 'job_site', 'title', 'job_url', 'apply_links', 'company', 'company_url',
  'location', 'work_mode', 'posted_at', 'salary', 'flags', 'desc_sig',
];
const CENTRAL = new Intl.DateTimeFormat('en-CA', {
  timeZone: 'America/Chicago',
  hourCycle: 'h23',
  year: 'numeric',
  month: '2-digit',
  day: '2-digit',
  hour: '2-digit',
  minute: '2-digit',
  second: '2-digit',
  timeZoneName: 'longOffset',
});

/** Central time with its offset, e.g. 2026-12-05T20:22:59-06:00. */
export function stamp(date) {
  const p = Object.fromEntries(CENTRAL.formatToParts(date).map(({ type, value }) => [type, value]));
  const offset = p.timeZoneName.replace('GMT', '');
  return `${p.year}-${p.month}-${p.day}T${p.hour}:${p.minute}:${p.second}${offset}`;
}

// The leading ' keeps Sheets from turning text into a date, number or formula.
const text = value => (value ? `'${value}` : '');
const quote = value => value.replaceAll('"', '""');
const hyperlink = (url, label) =>
  url ? `=HYPERLINK("${quote(url)}", "${quote(label)}")` : text(label);

/** 64-bit SimHash of the description, which the merger uses to match postings. */
async function descSig(html) {
  const words = plainText(html).toLowerCase().match(/[a-z0-9]+/g);
  if (!words) return '';
  const weights = new Array(64).fill(0);
  for (let i = 0; i < Math.max(1, words.length - 2); i += 1) {
    const shingle = new TextEncoder().encode(words.slice(i, i + 3).join(' '));
    const hash = new Uint8Array(await crypto.subtle.digest('SHA-1', shingle));
    for (let bit = 0; bit < 64; bit += 1) {
      weights[bit] += (hash[bit >> 3] >> (7 - (bit & 7))) & 1 ? 1 : -1;
    }
  }
  const bits = weights.map(w => (w > 0 ? '1' : '0')).join('');
  return bits.match(/.{4}/g).map(b => Number.parseInt(b, 2).toString(16)).join('');
}

/** Cell values by header name, for a USER_ENTERED append. */
export async function rowCells(site, job, flags, now) {
  return {
    job_id: text(job.job_id),
    scraped_at: text(stamp(now)),
    job_site: text(site),
    title: hyperlink(job.job_url, job.title),
    job_url: text(job.job_url),
    apply_links: text(job.apply_links.join('\n')),
    company: hyperlink(job.company_url, job.company),
    company_url: text(job.company_url),
    location: text(job.location),
    work_mode: text(job.work_mode),
    posted_at: text(job.posted_at),
    salary: text(job.salary),
    flags: text(flags.join(', ')),
    desc_sig: text(await descSig(job.description)),
  };
}
