// Runs collectFacts in real headless Chrome, since it depends on the page's DOM.
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { after, test } from 'node:test';

import { classify, collectFacts } from '../analyze.js';

const CHROME = process.env.CHROME ?? 'google-chrome';
const dir = mkdtempSync(join(tmpdir(), 'analyze-'));
after(() => rmSync(dir, { recursive: true, force: true }));

function analyze(path) {
  const html = readFileSync(new URL(path, import.meta.url), 'utf8');
  // Encoded, so the probe's own source doesn't match the markers it looks for.
  const source = Buffer.from(`return (${collectFacts})()`).toString('base64');
  const probe = `<script>{
    const facts = new Function(atob('${source}'))();
    const out = document.createElement('i');
    out.id = 'facts';
    out.textContent = encodeURIComponent(JSON.stringify(facts));
    document.body.append(out);
  }</script></body>`;
  const file = join(dir, 'page.html');
  writeFileSync(file, html.replace(/<\/body>/, () => probe));
  const args = ['--headless', '--disable-gpu', `--user-data-dir=${join(dir, 'profile')}`];
  const dom = execFileSync(CHROME, [...args, '--dump-dom', `file://${file}`], {
    encoding: 'utf8',
    stdio: ['ignore', 'pipe', 'ignore'],
    timeout: 60_000,
    maxBuffer: 64 * 1024 * 1024,
  });
  const facts = JSON.parse(decodeURIComponent(dom.match(/<i id="facts">([^<]*)<\/i>/)[1]));
  return { facts, kind: classify(facts).kind };
}

test('page data with jobs is a jobs page', () => {
  const { facts, kind } = analyze('../../tests/fixtures/remoterocketship.html');
  assert.equal(kind, 'jobs');
  assert.ok(facts.nextDataJobs > 0);
  for (const f of ['id', 'roleTitle', 'slug', 'url', 'company']) assert.ok(facts.jobFields.includes(f), f);
});

test('job cards without page data are still jobs, and lost Apply links are counted', () => {
  const { facts, kind } = analyze('pages/cards.html');
  assert.equal(kind, 'jobs');
  assert.equal(facts.hasNextData, false);
  assert.equal(facts.jobCards, 2);
  assert.equal(facts.cardsWithApplyLink, 1);
});

test('a bot check, a block and another page are told apart', () => {
  assert.equal(analyze('pages/check.html').kind, 'check');
  assert.equal(analyze('pages/blocked.html').kind, 'blocked');
  assert.equal(analyze('pages/other.html').kind, 'unknown');
});

test('HTTP 429 is a block whatever the page shows', () => {
  const { facts } = analyze('pages/other.html');
  assert.equal(classify({ ...facts, httpStatus: 429 }).kind, 'blocked');
});
