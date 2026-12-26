// One entry per site; each module gives LABEL, START_URL, INTERVAL_HOURS, MAX_PAGES, OPTION_KEYS,
// pageUrl, pageNumber, isSearch, isNewestFirst, reachHours, filterTexts, collectJobs and parseJob.
import * as echojobs from './echojobs.js';
import { BOARDS } from './getro.js';
import * as rocketship from './rocketship.js';

// Sites without a reader yet: the panel can record and open a search, and report how pages are built.
export const STUDIED = {}; // name: { LABEL, START_URL }

export const SITES = {
  [rocketship.SITE]: rocketship,
  [echojobs.SITE]: echojobs,
  ...Object.fromEntries(BOARDS.map(b => [b.SITE, b])),
};
