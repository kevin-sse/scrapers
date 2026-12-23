// One entry per site; each module gives LABEL, START_URL, MAX_PAGES, OPTION_KEYS,
// pageUrl, pageNumber, collectJobs and parseJob.
import * as rocketship from './rocketship.js';

export const SITES = { [rocketship.SITE]: rocketship };
