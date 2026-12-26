// EchoJobs: jobs are read from the list the page shows, as it holds no complete job data.
import { classify } from './location.js';
import { centralDate } from './rocketship.js';
import { clean } from './urls.js';

export const SITE = 'echojobs';
export const LABEL = 'EchoJobs';
export const START_URL =
  'https://echojobs.io/software-engineer-jobs?remote_type=fully_remote&posted=1&location=United+States&sort=newest';
export const INTERVAL_HOURS = 12;
export const MAX_PAGES = 1; // no page of results with a link to the next one has been seen yet
export const OPTION_KEYS = ['url', 'max_pages'];
const BASE = 'https://echojobs.io';
const HOUR_MS = 3_600_000;
const UNIT_HOURS = { m: 1 / 60, h: 1, d: 24, w: 168, mo: 720, y: 8760 };
const MODES = { fully_remote: 'remote', hybrid: 'hybrid', on_site: 'onsite' };
// Shown beside the location without a mark of their own.
const NOT_PLACES = /^(entry|mid|senior|staff|principal|lead|manager|director|executive)( level)?$|^(full-time|part-time|contract|internship)$/i;

export const pageUrl = url => url;
export const pageNumber = () => 1;
export const isSearch = url => /^\/([a-z0-9-]+-)?jobs(-in-[a-z-]+)?\/?$/.test(new URL(url).pathname);
export const isNewestFirst = url => new URL(url).searchParams.get('sort') === 'newest';
export const reachHours = url => (Number(new URL(url).searchParams.get('posted')) || 0) * 24 || null;

export function filterTexts(name, value) {
  if (!value) return [];
  if (name === 'remote_type') return [{ fully_remote: 'Remote', hybrid: 'Hybrid', on_site: 'On-site' }[value] ?? value];
  if (name === 'posted') return [value === '1' ? 'Last 24 hours' : `Last ${value} days`];
  if (name === 'sort') return value === 'newest' ? ['Newest first'] : [`sort: ${value}`];
  if (name === 'salary_min') return [`$${value}k+`];
  if (['location', 'seniority', 'employment_type', 'skills'].includes(name)) return [value];
  return [`${name}: ${value}`];
}

/** Runs inside the page, so it can use nothing defined outside itself. */
export function collectJobs() {
  const remoteType = new URLSearchParams(location.search).get('remote_type');
  return [...document.querySelectorAll('.listing-shell a[href^="/job/"]')].map(row => {
    const logo = row.querySelector('.company-mark img')?.getAttribute('src') ?? '';
    return {
      path: row.getAttribute('href'),
      title: row.querySelector('.job-title')?.textContent,
      company: row.querySelector('.job-company')?.firstChild?.textContent,
      // Google's icon service is asked for by the company's own address.
      domain: logo.includes('/s2/favicons') ? new URL(logo).searchParams.get('domain') : '',
      salary: row.querySelector('.fact.money')?.textContent,
      facts: [...row.querySelectorAll('.fact:not(.money)')].map(f => f.textContent),
      added: row.querySelector('.row-time')?.textContent,
      remoteType,
      readAt: Date.now(),
    };
  });
}

const text = value => (typeof value === 'string' ? value.trim() : '');

/** "10h ago" as a date; '' when the page words it another way. */
function addedDate(added, readAt) {
  const m = /^(\d+)\s*(mo|m|h|d|w|y)[a-z]* ago$/i.exec(text(added));
  return m ? centralDate(new Date(readAt - m[1] * UNIT_HOURS[m[2].toLowerCase()] * HOUR_MS)) : '';
}

/** One job in the sheet's terms, or null when it lacks a title, a company or a page of its own. */
export function parseJob(item) {
  const slug = /^\/job\/([A-Za-z0-9_-]+)$/.exec(text(item.path))?.[1];
  if (!slug || !text(item.title) || !text(item.company)) return null;
  const page = `${BASE}/job/${slug}`;
  const where = item.facts.map(text).filter(f => f && !NOT_PLACES.test(f)).join('; ');
  const place = classify(where);
  return {
    job_id: `echo-${slug}`,
    title: text(item.title),
    job_url: page, // the company's own link is only on that page
    apply_links: [page],
    company: text(item.company),
    company_url: item.domain ? (clean(`https://${item.domain}/`) ?? '') : '',
    location: where,
    // A row may name only a state, though the search asked for remote jobs.
    work_mode: place.mode ?? MODES[item.remoteType] ?? null,
    posted_at: addedDate(item.added, item.readAt),
    salary: text(item.salary),
    place,
    description: '',
  };
}
