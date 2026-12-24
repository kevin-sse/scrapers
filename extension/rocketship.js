// Same rules as src/scrapers/sources/remoterocketship.py; tests/rocketship.test.js compares the two.
import { classify } from './location.js';
import { clean, isCompanyForm } from './urls.js';

export const SITE = 'remoterocketship';
export const LABEL = 'Remote Rocketship';
// Used until a search is recorded: US engineering jobs, mid and senior, added in the last 24 hours.
export const START_URL =
  'https://www.remoterocketship.com/remote-jobs/?page=1&sort=DateAdded&locations=United+States' +
  '&jobTitle=Full-stack+Engineer%2CBackend+Engineer%2CFrontend+Engineer%2CSoftware+Engineer' +
  '&seniority=mid%2Csenior&companySize=1%2C10-51%2C200-11%2C50&posted=1';
export const INTERVAL_HOURS = 3;
export const MAX_PAGES = 3; // when the criteria cell has no max_pages
export const OPTION_KEYS = ['url', 'max_pages'];
const BASE = 'https://www.remoterocketship.com';
const MODES = new Set(['remote', 'hybrid', 'onsite']);
const CENTRAL = new Intl.DateTimeFormat('en-CA', {
  timeZone: 'America/Chicago',
  year: 'numeric',
  month: '2-digit',
  day: '2-digit',
});

export function pageUrl(url, page) {
  const out = new URL(url);
  out.searchParams.set('page', page);
  return out.href;
}

export const pageNumber = url => Number(new URL(url).searchParams.get('page') ?? 1);

/** False for one job's or one company's page, which also list jobs. */
export const isSearch = url => !/^\/(publicjobs|company)\//.test(new URL(url).pathname);

export const isNewestFirst = url => new URL(url).searchParams.get('sort') === 'DateAdded';

/** How far back a search goes in hours, or null when it has no limit. */
export const reachHours = url => (Number(new URL(url).searchParams.get('posted')) || 0) * 24 || null;

/** One filter of a search address in plain words. */
export function filterTexts(name, value) {
  if (name === 'sort' && value === 'DateAdded') return ['Newest first'];
  if (name === 'posted' && value === '1') return ['Last 24 hours'];
  // Written as "1,10-51,200": the comma is inside a range and the dash between two.
  if (name === 'companySize') return value.split('-').map(r => `${r.replace(',', '–')} people`);
  if (['jobTitle', 'seniority', 'locations'].includes(name)) {
    return value.split(',').filter(Boolean).map(v => v[0].toUpperCase() + v.slice(1));
  }
  return [`${name}: ${value}`];
}

/** Runs inside the page, so it can use nothing defined outside itself. */
export function collectJobs() {
  const data = JSON.parse(document.getElementById('__NEXT_DATA__').textContent);
  return data.props.pageProps.initialJobOpenings.map(j => ({
    id: j.id,
    roleTitle: j.roleTitle,
    slug: j.slug,
    url: j.url,
    created_at: j.created_at,
    location: j.location,
    locationType: j.locationType,
    salaryRange: j.salaryRange,
    jobDescriptionSummary: j.jobDescriptionSummary,
    company: { name: j.company?.name, slug: j.company?.slug, homePageURL: j.company?.homePageURL },
  }));
}

const text = value => (typeof value === 'string' ? value.trim() : '');

/** The date in the sheets' time zone, as YYYY-MM-DD. */
export const centralDate = date => CENTRAL.format(date);

function postedDate(value) {
  if (!text(value)) return '';
  const hasZone = /(z|[+-]\d\d:?\d\d)$/i.test(value.trim());
  const date = new Date(hasZone ? value.trim() : `${value.trim()}Z`);
  return Number.isNaN(date.getTime()) ? '' : centralDate(date);
}

export function salaryText(range) {
  if (!range?.min && !range?.max) return '';
  const short = n => {
    if (typeof n !== 'number' || !n) return '';
    return n >= 1000 ? `${Number((n / 1000).toPrecision(6))}k` : `${Number(n.toPrecision(6))}`;
  };
  const [low, high] = [short(range.min), short(range.max)];
  const span = low && high && low !== high ? `${low}–${high}` : low || high;
  return [span, text(range.currencyCode), text(range.salaryType)].filter(Boolean).join(' ');
}

/** One job in the sheet's terms, or null when it lacks an id or a page of its own. */
export function parseJob(item) {
  const id = String(item.id ?? '').trim();
  const slug = text(item.slug);
  const companySlug = text(item.company?.slug);
  if (!id || !slug || !companySlug) return null;
  const page = `${BASE}/publicjobs/company/${companySlug}/jobs/${slug}/`;
  const link = clean(item.url);
  const mode = text(item.locationType).toLowerCase();
  const place = classify(text(item.location));
  return {
    job_id: `rr-${id.replace(/[^A-Za-z0-9_-]/g, '_')}`,
    title: text(item.roleTitle),
    job_url: link && isCompanyForm(link) ? link : page,
    apply_links: link && link !== page ? [link, page] : [page],
    company: text(item.company.name),
    company_url: clean(item.company.homePageURL) ?? `${BASE}/company/${companySlug}/`,
    location: text(item.location),
    work_mode: MODES.has(mode) ? mode : null,
    posted_at: postedDate(item.created_at),
    salary: salaryText(item.salaryRange),
    place,
    description: text(item.jobDescriptionSummary),
  };
}
