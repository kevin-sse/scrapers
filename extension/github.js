// Sites read on GitHub whose address carries the filters, so a search can be recorded for them.
// The other GitHub sites are searched by title, or give one list that the criteria filter.
const board = (LABEL, START_URL) => ({ LABEL, START_URL });

export const GITHUB = {
  builtin: { ...board('Built In', 'https://builtin.com/jobs/remote/dev-engineering'), under: '/jobs' },
  jobright: board('Jobright', 'https://jobright.ai/remote-jobs'),
  simplify: { ...board('Simplify', 'https://simplify.jobs/l/List-Remote-Software-Engineering-Jobs-2026'), under: '/l/' },
  dynamitejobs: { ...board('Dynamite Jobs', 'https://dynamitejobs.com/category/remote-development-jobs'), under: '/category/' },
  accel: board('Accel', 'https://jobs.accel.com/jobs'),
  generalcatalyst: board('General Catalyst', 'https://jobs.generalcatalyst.com/jobs'),
  khosla: board('Khosla Ventures', 'https://jobs.khoslaventures.com/jobs'),
  insightpartners: board('Insight Partners', 'https://jobs.insightpartners.com/jobs'),
  lererhippeau: board('Lerer Hippeau', 'https://jobs.lererhippeau.com/jobs'),
  purposejobs: board('Purpose Jobs', 'https://www.purpose.jobs/discover/jobs'),
};

/** The address to record from an open page: its first page. Throws when it isn't a list of jobs. */
export function searchAddress(site, address) {
  const { LABEL, START_URL, under } = GITHUB[site];
  const [url, start] = [new URL(address), new URL(START_URL)];
  const path = url.pathname.replace(/\/$/, '');
  if (url.origin !== start.origin || !(under ? url.pathname.startsWith(under) : path === start.pathname)) {
    throw new Error(`This page is not a ${LABEL} job list. Open the list of jobs first.`);
  }
  url.hash = '';
  // Deleting a parameter rewrites the others, so leave an address without one alone.
  if (url.searchParams.has('page')) url.searchParams.delete('page');
  return url.href;
}

/** Filters of an address for people; Getro boards pack theirs in one encoded `filter`. */
export function filterTexts(name, value) {
  if (name === 'filter') {
    try {
      return Object.values(JSON.parse(atob(value))).flat().map(String);
    } catch {
      return ['Your filters'];
    }
  }
  if (['job_functions', 'searchable_locations'].includes(name)) return value.split(',').filter(Boolean);
  if (['jobTitle', 'search'].includes(name)) return value ? [value] : [];
  return value ? [`${name}: ${value}`] : [];
}
