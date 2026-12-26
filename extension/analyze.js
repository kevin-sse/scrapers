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
      const jobs = props.initialJobOpenings ?? props.initialState?.jobs?.found; // Rocketship, Getro
      if (Array.isArray(jobs)) {
        facts.nextDataJobs = jobs.length;
        facts.jobFields = Object.keys(jobs[0] ?? {});
        facts.jobsWithLink = jobs.filter(j => typeof j?.url === 'string' && j.url).length;
      }
    } catch {
      // Left as "present but unreadable": hasNextData true, nextDataJobs null.
    }
  }
  // EchoJobs has no page data, only its list, which is complete once the footer is there.
  const list = document.querySelector('.site-footer') && document.querySelector('.listing-shell');
  if (list) {
    const links = [...list.querySelectorAll('a[href^="/job/"]')];
    const jobs = links.filter(a => a.querySelector('.job-title') && a.querySelector('.job-company'));
    // Links without a readable job mean the page changed, which must not pass for 0 jobs.
    if (jobs.length || !links.length) facts.nextDataJobs = jobs.length;
  }
  return facts;
}

const CHECK_TITLE = /just a moment|attention required|security checkpoint|verify(ing)? you are human/i;
const CHECK_TEXT = /verify(ing)? (that )?you are (a )?human|checking your browser|performing security verification/i;
const BLOCK_TEXT = /you have been blocked|this request was blocked|failed to verify your browser|you are being rate limited|error 1015/i;

/** Runs inside the page: where a site without a reader yet keeps its jobs. */
export function collectStructure() {
  const count = (map, key) => map.set(key, (map.get(key) ?? 0) + 1);
  const top = map => Object.fromEntries([...map].sort((a, b) => b[1] - a[1]).slice(0, 15));
  const types = new Map();
  let firstJobFields = [];
  const visit = node => {
    if (Array.isArray(node)) return node.forEach(visit);
    if (!node || typeof node !== 'object') return undefined;
    if (node['@type']) count(types, String(node['@type']));
    if (node['@type'] === 'JobPosting' && !firstJobFields.length) firstJobFields = Object.keys(node);
    return Object.values(node).forEach(visit);
  };
  const dataScripts = [];
  for (const script of document.querySelectorAll('script[type*="json"], script[id]')) {
    dataScripts.push({ id: script.id, type: script.type, length: script.textContent.length });
    if (script.type !== 'application/ld+json') continue;
    try {
      visit(JSON.parse(script.textContent));
    } catch {
      count(types, 'unreadable');
    }
  }
  // Only the shape of each address: "/company/acme-12/dev-34" becomes "/company/*/*".
  const sameSite = new Map();
  const otherSites = new Map();
  for (const a of document.querySelectorAll('a[href]')) {
    if (!/^https?:$/.test(a.protocol)) continue;
    if (a.host !== location.host) count(otherSites, a.host);
    else count(sameSite, a.pathname.split('/').map((s, i) => (i > 1 && s ? '*' : s)).join('/'));
  }
  const attributes = new Map();
  for (const node of document.querySelectorAll('body *')) {
    for (const { name } of node.attributes) if (name.startsWith('data-')) count(attributes, name);
  }
  return {
    jsonLdTypes: top(types),
    firstJobFields,
    dataScripts: dataScripts.slice(0, 15),
    links: top(sameSite),
    otherSites: top(otherSites),
    dataAttributes: top(attributes),
    hasNextPageLink: Boolean(document.querySelector('a[rel~="next"], link[rel~="next"]')),
  };
}

/** What the page is: {kind: jobs | check | blocked | unknown, message}. */
export function classify(facts) {
  if (facts.httpStatus === 429 || (BLOCK_TEXT.test(facts.text) && !facts.jobCards)) {
    return { kind: 'blocked', message: 'The site refused this browser. Leave it for a while.' };
  }
  if (facts.nextDataJobs > 0) {
    return { kind: 'jobs', message: `${facts.nextDataJobs} jobs on the page.` };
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
