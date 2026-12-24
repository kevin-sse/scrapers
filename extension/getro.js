// Job boards of investors, all built by Getro: one page format, so one reader for every board.
import { classify } from './location.js';
import { centralDate, salaryText } from './rocketship.js';
import { clean } from './urls.js';

const MODES = { remote: 'remote', hybrid: 'hybrid', on_site: 'onsite' };
const text = value => (typeof value === 'string' ? value.trim() : '');
const texts = value => (Array.isArray(value) ? value.map(text).filter(Boolean) : []);

/** Runs inside the page, so it can use nothing defined outside itself. */
function collectJobs() {
  const data = JSON.parse(document.getElementById('__NEXT_DATA__').textContent);
  return data.props.pageProps.initialState.jobs.found.map(j => ({
    id: j.id,
    title: j.title,
    url: j.url,
    createdAt: j.createdAt,
    workMode: j.workMode,
    locations: j.locations,
    searchableLocations: j.searchableLocations,
    company: j.organization?.name,
    pay: j.compensationPublic
      ? {
          min: j.compensationAmountMinCents / 100,
          max: j.compensationAmountMaxCents / 100,
          currencyCode: j.compensationCurrency,
          salaryType: j.compensationPeriod && `per ${j.compensationPeriod}`,
        }
      : null,
  }));
}

/** One job in the sheet's terms, or null when it lacks an id or a link to the company's posting. */
export function parseJob(item) {
  const id = String(item.id ?? '').trim();
  const link = clean(item.url);
  if (!id || !link) return null;
  const locations = texts(item.locations);
  const place = classify([...locations, ...texts(item.searchableLocations)].join('; '));
  return {
    // The same job has the same id on every board, so a second board doesn't add it again.
    job_id: `getro-${id.replace(/[^A-Za-z0-9_-]/g, '_')}`,
    title: text(item.title),
    job_url: link,
    apply_links: [link],
    company: text(item.company),
    company_url: '', // the board's own page would pass for the company's site
    location: locations.join('; '),
    work_mode: MODES[item.workMode] ?? place.mode,
    posted_at: item.createdAt ? centralDate(new Date(item.createdAt * 1000)) : '',
    salary: salaryText(item.pay),
    place,
    description: '',
  };
}

function filterTexts(name, value) {
  if (name === 'job_functions' || name === 'searchable_locations') return value.split(',').filter(Boolean);
  if (name !== 'filter') return [`${name}: ${value}`];
  try {
    return Object.values(JSON.parse(atob(value))).flat().map(String);
  } catch {
    return ['Your filters'];
  }
}

function board(site, label, url, intervalHours) {
  return {
    SITE: site,
    LABEL: label,
    START_URL: url,
    INTERVAL_HOURS: intervalHours,
    MAX_PAGES: 1, // the address can't ask for a second page
    OPTION_KEYS: ['url', 'max_pages'],
    pageUrl: address => address,
    pageNumber: () => 1,
    isSearch: address => /\/jobs\/?$/.test(new URL(address).pathname),
    isNewestFirst: () => true,
    reachHours: () => null,
    filterTexts,
    collectJobs,
    parseJob,
  };
}

const SEARCH = '?job_functions=Software%20Engineering&searchable_locations=Remote';

export const BOARDS = [
  board('accel', 'Accel', `https://jobs.accel.com/jobs${SEARCH}`, 12),
  board('generalcatalyst', 'General Catalyst', `https://jobs.generalcatalyst.com/jobs${SEARCH}`, 12),
  board('khosla', 'Khosla Ventures', `https://jobs.khoslaventures.com/jobs${SEARCH}`, 24),
  board('insightpartners', 'Insight Partners', `https://jobs.insightpartners.com/jobs${SEARCH}`, 24),
  board('lererhippeau', 'Lerer Hippeau', `https://jobs.lererhippeau.com/jobs${SEARCH}`, 24),
  board('purposejobs', 'Purpose Jobs', `https://www.purpose.jobs/discover/jobs${SEARCH}`, 12),
];
