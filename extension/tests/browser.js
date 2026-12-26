// Runs the extension in headless Chrome, where every address leads to a local server.
import assert from 'node:assert/strict';
import { execFileSync, spawn } from 'node:child_process';
import { generateKeyPairSync } from 'node:crypto';
import { mkdtempSync, readFileSync, rmSync } from 'node:fs';
import { createServer } from 'node:https';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';

const CHROME = process.env.CHROME ?? 'google-chrome';
const EXTENSION = fileURLToPath(new URL('..', import.meta.url)).replace(/\/$/, '');
const read = path => readFileSync(new URL(path, import.meta.url), 'utf8');
export const PAGES = {
  check: [403, read('pages/check.html')],
  jobs: [200, read('../../tests/fixtures/remoterocketship.html')],
  blocked: [403, read('pages/blocked.html')],
  getro: [200, read('pages/getro.html')],
  echojobs: [200, read('pages/echojobs.html')],
};
const values = (maxPages, row) => ({
  Scrapers: [
    ['site', 'criteria', 'sheet', ...Object.keys(row)],
    ['_default', '{"title_include":["software engineer","full stack"],"title_exclude":["ops"],"max_age_days":36500}'],
    ['remoterocketship', JSON.stringify({ source: { max_pages: maxPages } }), 'https://docs.google.com/spreadsheets/d/OWN/edit', ...Object.values(row)],
  ],
  '2026-12-07': [['job_id'], ['rr-21021472']],
});
export const sleep = ms => new Promise(resolve => setTimeout(resolve, ms));

/** A server that answers page n with `serve(n)`, and a way to launch Chrome against it. */
export async function startBrowserTest(serve, maxPages, row = {}) {
  const sheet = values(maxPages, row);
  const dir = mkdtempSync(join(tmpdir(), 'extension-'));
  const loads = []; // page numbers asked for, in order
  const addresses = []; // and their query strings
  const faults = { append: false }; // true makes adding rows fail
  let signIns = 0;
  const scopes = [];
  const scopeOf = body => {
    const claims = new URLSearchParams(body).get('assertion').split('.')[1];
    return JSON.parse(Buffer.from(claims, 'base64url')).scope.split('/').at(-1);
  };
  // Understands only the ranges the extension asks for: a tab, its first row, one column.
  const range = text => {
    const [, tab, row, column] = /^'([^']+)'(?:!(?:(1):1|([A-Z])2:\3))?$/.exec(text);
    if (row) return sheet[tab].slice(0, 1);
    const at = column?.charCodeAt(0) - 65;
    // Sheets drops the leading ' that marks a cell as text.
    return column ? sheet[tab].slice(1).map(r => [r[at].replace(/^'/, '')]) : sheet[tab];
  };
  const write = async (url, req) => {
    const body = JSON.parse(Buffer.concat(await req.toArray()));
    if (body.requests) {
      const [{ addSheet }, { updateCells }] = body.requests;
      const names = updateCells.rows[0].values.map(v => v.userEnteredValue.stringValue);
      sheet[addSheet.properties.title] = [names];
    } else if (body.data) {
      for (const { range: cell, values: [[value]] } of body.data) {
        const [, letter, number] = /^'Scrapers'!([A-Z])(\d+)$/.exec(cell);
        sheet.Scrapers[number - 1][letter.charCodeAt(0) - 65] = value;
      }
    } else {
      sheet[/'([^']+)'!A1:append$/.exec(decodeURIComponent(url.pathname))[1]].push(...body.values);
    }
  };

  const certificate = ['-keyout', join(dir, 'key.pem'), '-out', join(dir, 'cert.pem')];
  execFileSync('openssl', ['req', '-x509', '-newkey', 'rsa:2048', '-nodes', '-days', '1', '-subj', '/CN=test', ...certificate], { stdio: 'ignore' });
  const tls = { key: readFileSync(join(dir, 'key.pem')), cert: readFileSync(join(dir, 'cert.pem')) };
  const server = createServer(tls, (req, res) => {
    const url = new URL(req.url, `https://${req.headers.host}`);
    const json = data => res.setHeader('content-type', 'application/json').end(JSON.stringify(data));
    if (url.hostname === 'oauth2.googleapis.com') {
      signIns += 1;
      req.on('data', d => scopes.push(scopeOf(String(d))));
      return json({ access_token: 'T' });
    }
    if (url.hostname === 'sheets.googleapis.com') {
      if (faults.append && url.pathname.endsWith('append')) return res.writeHead(500).end('{}');
      if (req.method === 'POST') return write(url, req).then(() => json({}));
      if (url.pathname.endsWith(':batchGet')) {
        return json({ valueRanges: url.searchParams.getAll('ranges').map(r => ({ values: range(r) })) });
      }
      return json({ sheets: Object.keys(sheet).map(title => ({ properties: { title } })) });
    }
    if (url.hostname === 'echojobs.io') {
      return res.writeHead(200, { 'content-type': 'text/html; charset=utf-8' }).end(PAGES.echojobs[1]);
    }
    if (url.hostname === 'www.purpose.jobs') {
      return res.writeHead(200, { 'content-type': 'text/html; charset=utf-8' }).end(PAGES.getro[1]);
    }
    if (!url.pathname.startsWith('/remote-jobs')) return res.writeHead(404).end();
    const number = Number(url.searchParams.get('page'));
    loads.push(number);
    addresses.push(url.search);
    const [status, html, { location, hang } = {}] = serve(number);
    if (location) return res.writeHead(status, { location }).end();
    if (hang) return res.writeHead(status, { 'content-type': 'text/html; charset=utf-8' }).write(html);
    return res.writeHead(status, { 'content-type': 'text/html; charset=utf-8' }).end(html);
  });
  await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));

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
    const run = () => evaluate("chrome.storage.local.get().then(s => s['run:remoterocketship'])");
    const until = async (what, check, limitMs = 35_000) => {
      for (const end = Date.now() + limitMs; Date.now() < end; await sleep(200)) {
        if (await check().catch(() => false)) return;
      }
      assert.fail(`timed out: ${what}; run: ${JSON.stringify(await run())}`);
    };
    return {
      until,
      untilState: state => until(state, async () => (await run())?.state === state),
      evaluate,
      siteTabs,
      run,
      badge: () => evaluate('chrome.action.getBadgeText({})'),
      // The panel redraws a moment after the run changes, so the button may not be there yet.
      click: (action, site = 'remoterocketship') =>
        until(`button ${action}`, () =>
          evaluate(`(b => Boolean(b) && (b.click(), true))(document.querySelector('[data-site=${site}] [data-action="${action}"]:not(:disabled)'))`)),
      async setUp() {
        const pem = generateKeyPairSync('rsa', { modulusLength: 2048 }).privateKey.export({ type: 'pkcs8', format: 'pem' });
        const creds = JSON.stringify({ type: 'service_account', client_email: 'robot@example.com', private_key: pem });
        // Open means the saved settings are in, so they can't overwrite what is filled in here.
      await until('panel', () => evaluate("document.getElementById('settings').open"));
        await evaluate(`document.getElementById('key').value = ${JSON.stringify(creds)};
          document.getElementById('jobs-sheet').value = 'JOBS';
          document.getElementById('connect').click()`);
        await until('connected', () => evaluate("document.getElementById('settings-message').textContent.startsWith('Connected')"));
      },
      async stopWorker() {
        await send('ServiceWorker.enable', {}, panel);
        await send('ServiceWorker.stopAllWorkers', {}, panel);
        const running = async () =>
          (await send('Target.getTargets')).targetInfos.some(t => t.type === 'service_worker');
        while (await running()) await sleep(100);
      },
      async reloadSite() {
        const [tab] = await siteTabs();
        const session = await attach(tab.targetId);
        const value = async expression =>
          (await send('Runtime.evaluate', { expression, returnByValue: true }, session)).result.value;
        await value('window.old = true');
        await send('Page.reload', {}, session);
        await until('page reloaded', () => value("!window.old && document.readyState === 'complete'"));
      },
      async close() {
        await send('Browser.close').catch(() => {});
        await exited;
      },
    };
  }
  return {
    launch,
    loads,
    addresses,
    faults,
    sheet,
    scopes,
    signIns: () => signIns,
    close() {
      server.closeAllConnections();
      server.close();
      rmSync(dir, { recursive: true, force: true, maxRetries: 5, retryDelay: 200 });
    },
  };
}
