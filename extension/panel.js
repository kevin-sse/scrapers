import { classify, collectFacts } from './analyze.js';
import { collectJobs, parseJob } from './rocketship.js';
import { isCompanyForm } from './urls.js';

const LABELS = {
  jobs: 'Jobs page',
  check: 'Bot check',
  blocked: 'Blocked',
  unknown: 'Unknown page',
  error: 'Could not read the page',
};
const el = id => document.getElementById(id);
let analyzedTab = null;

function show(kind, message, report = '') {
  el('result').hidden = false;
  el('result').dataset.kind = kind;
  el('kind').textContent = LABELS[kind];
  el('message').textContent = message;
  el('more').hidden = !report;
  el('report').textContent = report;
  el('jobs').replaceChildren();
}

function link(url, label = url) {
  const a = document.createElement('a');
  a.href = url;
  a.target = '_blank';
  a.rel = 'noreferrer';
  a.textContent = label;
  return a;
}

function line(...parts) {
  const div = document.createElement('div');
  div.append(...parts);
  return div;
}

function jobItem(job) {
  const li = document.createElement('li');
  const title = document.createElement('strong');
  title.textContent = job.title;
  const facts = [job.location, job.posted_at, job.salary].filter(Boolean).join(' · ');
  const own = isCompanyForm(job.job_url);
  li.append(
    line(title),
    line(link(job.company_url, job.company), ` · ${facts}`),
    line(own ? 'Company link: ' : 'No company link, only: ', link(job.job_url)),
  );
  return li;
}

async function runInPage(tabId, func) {
  const [frame] = await chrome.scripting.executeScript({ target: { tabId }, func });
  return frame.result;
}

async function analyze() {
  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
  // Chrome hides the URL of any site the extension has no access to.
  if (!tab?.url) {
    show('error', 'Open a Remote Rocketship page first; other sites are not set up yet.');
    return;
  }
  try {
    const facts = await runInPage(tab.id, collectFacts);
    const { kind, message } = classify(facts);
    analyzedTab = tab.id;
    // Page text can hold account details, so only its length goes in the report.
    const { text, ...rest } = facts;
    show(kind, message, JSON.stringify({ kind, ...rest, textLength: text.length }, null, 2));
    if (facts.nextDataJobs > 0) {
      const jobs = (await runInPage(tab.id, collectJobs)).map(parseJob).filter(Boolean);
      const own = jobs.filter(j => isCompanyForm(j.job_url)).length;
      el('message').textContent = `${jobs.length} jobs, ${own} with a company link.`;
      el('jobs').replaceChildren(...jobs.map(jobItem));
    }
  } catch (e) {
    show('error', e.message);
  }
}

async function save() {
  try {
    const html = await runInPage(analyzedTab, () => document.documentElement.outerHTML);
    const link = document.createElement('a');
    link.href = URL.createObjectURL(new Blob([html], { type: 'text/html' }));
    link.download = `page-${el('result').dataset.kind}.html`;
    link.click();
    URL.revokeObjectURL(link.href);
  } catch (e) {
    show('error', e.message);
  }
}

el('analyze').addEventListener('click', analyze);
el('save').addEventListener('click', save);
el('copy').addEventListener('click', () => navigator.clipboard.writeText(el('report').textContent));
