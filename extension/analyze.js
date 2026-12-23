/** Runs inside the page, so it can use nothing defined outside itself. */
export function collectFacts() {
  const nav = performance.getEntriesByType('navigation')[0];
  const facts = {
    url: location.href,
    title: document.title,
    httpStatus: nav?.responseStatus ?? 0,
    hasNextData: false,
    nextDataJobs: null,
    nextDataPage: '',
    pagePropsKeys: [],
    jobFields: [],
    jobsWithLink: 0,
    jobCards: document.querySelectorAll('[data-component="job-card"]').length,
    cardsWithApplyLink: 0,
    // Not every /cdn-cgi/challenge-platform/ script: Cloudflare adds some to normal pages too.
    hasCheckMarkup: Boolean(
      document.querySelector(
        '#challenge-form, #challenge-error-text, #cf-challenge-running, ' +
          'script[src*="/challenge-platform/"][src*="/orchestrate/"], ' +
          'script[src*="captcha-delivery.com"], iframe[src*="captcha-delivery.com"]',
      ),
    ) || [...document.scripts].some(s => s.textContent.includes('_cf_chl_opt')),
    text: (document.body?.innerText ?? '').slice(0, 2000),
  };
  for (const card of document.querySelectorAll('[data-component="job-card"]')) {
    const apply = [...card.querySelectorAll('a[href^="http"]')].some(
      a => a.textContent.trim() === 'Apply',
    );
    if (apply) facts.cardsWithApplyLink += 1;
  }
  const script = document.getElementById('__NEXT_DATA__');
  if (script) {
    facts.hasNextData = true;
    try {
      const data = JSON.parse(script.textContent);
      const props = data.props?.pageProps ?? {};
      facts.nextDataPage = String(data.page ?? '');
      facts.pagePropsKeys = Object.keys(props);
      const jobs = props.initialJobOpenings;
      if (Array.isArray(jobs)) {
        facts.nextDataJobs = jobs.length;
        facts.jobFields = Object.keys(jobs[0] ?? {});
        facts.jobsWithLink = jobs.filter(j => typeof j?.url === 'string' && j.url).length;
      }
    } catch {
      // Left as "present but unreadable": hasNextData true, nextDataJobs null.
    }
  }
  return facts;
}

const CHECK_TITLE = /just a moment|attention required|verify(ing)? you are human/i;
const CHECK_TEXT = /verify(ing)? (that )?you are (a )?human|checking your browser|performing security verification/i;
const BLOCK_TEXT = /you have been blocked|you are being rate limited|error 1015/i;

/** What the page is: {kind: jobs | check | blocked | unknown, message}. */
export function classify(facts) {
  if (facts.httpStatus === 429 || (BLOCK_TEXT.test(facts.text) && !facts.jobCards)) {
    return { kind: 'blocked', message: 'The site refused this browser. Leave it for a while.' };
  }
  if (facts.nextDataJobs > 0) {
    return { kind: 'jobs', message: `${facts.nextDataJobs} jobs in the page data.` };
  }
  if (facts.jobCards > 0) {
    return {
      kind: 'jobs',
      message: `${facts.jobCards} job cards, but no page data: this needs a new parser.`,
    };
  }
  if (facts.hasCheckMarkup || CHECK_TITLE.test(facts.title) || CHECK_TEXT.test(facts.text)) {
    return { kind: 'check', message: 'Bot check. Pass it in the page, then analyze again.' };
  }
  return { kind: 'unknown', message: 'Page not recognized. This does not mean 0 jobs.' };
}
