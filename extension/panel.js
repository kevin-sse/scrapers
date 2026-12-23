import { classify, collectFacts } from './analyze.js';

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
