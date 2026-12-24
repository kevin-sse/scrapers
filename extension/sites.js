// One entry per site; each module gives LABEL, START_URL, INTERVAL_HOURS, MAX_PAGES, OPTION_KEYS,
// pageUrl, pageNumber, isSearch, isNewestFirst, reachHours, filterTexts, collectJobs and parseJob.
import { BOARDS } from './getro.js';
import * as rocketship from './rocketship.js';

// Sites without a reader yet: the panel can record and open a search, and report how pages are built.
export const STUDIED = {
  startupjobs: { LABEL: 'startup.jobs', START_URL: 'https://startup.jobs/roles/software-engineer/remote' },
  jobgether: { LABEL: 'Jobgether', START_URL: 'https://jobgether.com/remote-jobs/united-states/software-engineer' },
  echojobs: { LABEL: 'EchoJobs', START_URL: 'https://echojobs.io/software-engineer-jobs' },
};

export const SITES = {
  [rocketship.SITE]: rocketship,
  ...Object.fromEntries(BOARDS.map(b => [b.SITE, b])),
};
