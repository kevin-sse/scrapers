// Runs the extension in headless Chrome. Every address leads to the local server below.
import assert from 'node:assert/strict';
import { execFileSync, spawn } from 'node:child_process';
import { generateKeyPairSync } from 'node:crypto';
import { mkdtempSync, readFileSync, rmSync } from 'node:fs';
import { createServer } from 'node:https';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { after, test } from 'node:test';
import { fileURLToPath } from 'node:url';

const CHROME = process.env.CHROME ?? 'google-chrome';
const EXTENSION = fileURLToPath(new URL('..', import.meta.url)).replace(/\/$/, '');
const read = path => readFileSync(new URL(path, import.meta.url), 'utf8');
const PAGES = {
  check: [403, read('pages/check.html')],
  jobs: [200, read('../../tests/fixtures/remoterocketship.html')],
  blocked: [403, read('pages/blocked.html')],
};
const VALUES = {
  "'Scrapers'": [
    ['site', 'criteria', 'sheet'],
    ['_default', '{"title_include":["software engineer","full stack"],"title_exclude":["ops"],"max_age_days":36500}'],
    ['remoterocketship', '', 'https://docs.google.com/spreadsheets/d/OWN/edit'],
  ],
  "'2026-12-07'!1:1": [['job_id']],
  "'2026-12-07'!A2:A": [['rr-21021472']],
};
const sleep = ms => new Promise(resolve => setTimeout(resolve, ms));

const dir = mkdtempSync(join(tmpdir(), 'extension-'));
let page = 'check';
let pageLoads = 0;
let signIns = 0;
let chrome = null;

const certificate = ['-keyout', join(dir, 'key.pem'), '-out', join(dir, 'cert.pem')];
execFileSync('openssl', ['req', '-x509', '-newkey', 'rsa:2048', '-nodes', '-days', '1', '-subj', '/CN=test', ...certificate], { stdio: 'ignore' });
const tls = { key: readFileSync(join(dir, 'key.pem')), cert: readFileSync(join(dir, 'cert.pem')) };
const server = createServer(tls, (req, res) => {
  const url = new URL(req.url, `https://${req.headers.host}`);
  const json = data => res.setHeader('content-type', 'application/json').end(JSON.stringify(data));
  if (url.hostname === 'oauth2.googleapis.com') {
    signIns += 1;
    return json({ access_token: 'T' });
  }
  if (url.hostname === 'sheets.googleapis.com') {
    if (!url.pathname.endsWith(':batchGet')) return json({ sheets: [{ properties: { title: '2026-12-07' } }] });
    return json({ valueRanges: url.searchParams.getAll('ranges').map(r => ({ values: VALUES[r] })) });
  }
  if (!url.pathname.startsWith('/remote-jobs')) return res.writeHead(404).end();
  pageLoads += 1;
  const [status, html] = PAGES[page];
  return res.writeHead(status, { 'content-type': 'text/html; charset=utf-8' }).end(html);
});
await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));

after(async () => {
  await chrome?.close();
  server.closeAllConnections();
  server.close();
  rmSync(dir, { recursive: true, force: true, maxRetries: 5, retryDelay: 200 });
});

async function launch() {
  const child = spawn(CHROME, [
    '--headless=new', '--no-first-run', '--disable-gpu', '--ignore-certificate-errors',
    `--host-resolver-rules=MAP * 127.0.0.1:${server.address().port}`,
    '--remote-debugging-pipe', '--enable-unsafe-extension-debugging',
    `--user-data-dir=${join(dir, 'profile')}`, 'about:blank',
  ], { stdio: ['ignore', 'ignore', 'ignore', 'pipe', 'pipe'] });
  const exited = new Promise(resolve => child.once('exit', resolve));
  const pending = new Map();
  let buffer = '';
  let lastId = 0;
  child.stdio[4].setEncoding('utf8').on('data', data => {
    const messages = (buffer + data).split('\0');
    buffer = messages.pop();
    for (const m of messages.map(JSON.parse)) pending.get(m.id)?.(m);
  });
  const send = async (method, params = {}, sessionId = undefined) => {
    const id = (lastId += 1);
    const reply = new Promise(resolve => pending.set(id, resolve));
    child.stdio[3].write(`${JSON.stringify({ id, method, params, sessionId })}\0`);
    const { result, error } = await reply;
    if (error) throw new Error(`${method}: ${error.message}`);
    return result;
  };
  const attach = async targetId => (await send('Target.attachToTarget', { targetId, flatten: true })).sessionId;
  const { id } = await send('Extensions.loadUnpacked', { path: EXTENSION });
  const { targetId } = await send('Target.createTarget', { url: `chrome-extension://${id}/panel.html` });
  const panel = await attach(targetId);
  const evaluate = async expression => {
    const options = { expression, awaitPromise: true, returnByValue: true };
    const { result, exceptionDetails } = await send('Runtime.evaluate', options, panel);
    if (exceptionDetails) throw new Error(exceptionDetails.exception?.description ?? 'failed');
    return result.value;
  };
  const siteTabs = async () =>
    (await send('Target.getTargets')).targetInfos.filter(t => t.type === 'page' && t.url.includes('remoterocketship'));
  return {
    evaluate,
    siteTabs,
    run: () => evaluate("chrome.storage.local.get().then(s => s['run:remoterocketship'])"),
    badge: () => evaluate('chrome.action.getBadgeText({})'),
    click: action => evaluate(`document.querySelector('[data-action="${action}"]').click()`),
    async stopWorker() {
      await send('ServiceWorker.enable', {}, panel);
      await send('ServiceWorker.stopAllWorkers', {}, panel);
      await until('worker stopped', async () =>
        !(await send('Target.getTargets')).targetInfos.some(t => t.type === 'service_worker'));
    },
    async reloadSite() {
      const [tab] = await siteTabs();
      await send('Page.reload', {}, await attach(tab.targetId));
    },
    async close() {
      chrome = null;
      await send('Browser.close').catch(() => {});
      await exited;
    },
  };
}

async function until(what, check, limitMs = 22_000) {
  for (const end = Date.now() + limitMs; Date.now() < end; await sleep(200)) {
    if (await check().catch(() => false)) return;
  }
  assert.fail(`timed out: ${what}; run: ${JSON.stringify(await chrome.run())}`);
}
const untilState = state => until(state, async () => (await chrome.run())?.state === state);

test('a bot check waits for you, survives a restart and resumes', { timeout: 120_000 }, async () => {
  chrome = await launch();
  const pem = generateKeyPairSync('rsa', { modulusLength: 2048 }).privateKey.export({ type: 'pkcs8', format: 'pem' });
  const creds = JSON.stringify({ type: 'service_account', client_email: 'robot@example.com', private_key: pem });
  await until('panel', () => chrome.evaluate("Boolean(document.querySelector('[data-action=start]'))"));
  await chrome.evaluate(`document.getElementById('key').value = ${JSON.stringify(creds)};
    document.getElementById('jobs-sheet').value = 'JOBS';
    document.getElementById('connect').click()`);
  await until('connected', () => chrome.evaluate("document.getElementById('settings-message').textContent.startsWith('Connected')"));

  await chrome.click('start');
  await untilState('check');
  await until('red badge', async () => (await chrome.badge()) === '1');
  await sleep(3000);
  assert.equal(pageLoads, 1, 'the page is left alone while it waits');

  await chrome.stopWorker(); // Chrome does this itself after 30 idle seconds
  await chrome.click('resume');
  await until('still a check', async () => /^Still/.test((await chrome.run()).message));
  assert.equal(pageLoads, 1, 'Resume looks at the page without reloading it');

  await chrome.close();
  chrome = await launch();
  await until('badge after restart', async () => (await chrome.badge()) === '1');
  assert.equal((await chrome.run()).state, 'check');

  await until('panel', () => chrome.evaluate("Boolean(document.querySelector('[data-action=open]'))"));
  await chrome.click('open');
  await until('page open', async () => (await chrome.siteTabs()).length === 1);
  page = 'jobs';
  await chrome.reloadSite(); // stands in for you passing the check
  await sleep(500);
  await chrome.click('resume');
  await untilState('done');
  const done = await chrome.run();
  assert.deepEqual(done.jobs.map(j => j.decision.state), ['new', 'saved', 'filtered']);
  assert.equal(done.history[0].check, 'you');
  await until('badge cleared', async () => (await chrome.badge()) === '');

  signIns = 0;
  await chrome.click('start');
  await until('second run', async () => (await chrome.run()).history.length === 2);
  assert.equal(signIns, 1, 'a run reads the sheets once');
  assert.equal((await chrome.run()).history[0].check, 'none');

  page = 'blocked';
  await chrome.click('start');
  await untilState('problem');
  assert.match((await chrome.run()).message, /refused/);
});
