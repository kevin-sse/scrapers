// One entry per site; each module gives LABEL, START_URL, MAX_PAGES, OPTION_KEYS, pageUrl,
// pageNumber, isSearch, isNewestFirst, collectJobs and parseJob.
import * as rocketship from './rocketship.js';

// Sites without a reader yet: the panel can record and open a search, and report how pages are built.
export const STUDIED = { startupjobs: { LABEL: 'startup.jobs', START_URL: 'https://startup.jobs/' } };

export const SITES = { [rocketship.SITE]: rocketship };
