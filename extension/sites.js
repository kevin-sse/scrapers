// One entry per site; each module gives LABEL, START_URL, MAX_PAGES, OPTION_KEYS,
// pageUrl, pageNumber, collectJobs and parseJob.
import * as rocketship from './rocketship.js';

// Sites without a reader yet: the panel can only report how their pages are built.
export const STUDIED = ['https://startup.jobs'];

export const SITES = { [rocketship.SITE]: rocketship };
