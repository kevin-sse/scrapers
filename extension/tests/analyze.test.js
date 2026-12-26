// Runs collectFacts in real headless Chrome, since it depends on the page's DOM.
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { after, test } from 'node:test';

import { classify, collectFacts, collectStructure } from '../analyze.js';

const CHROME = process.env.CHROME ?? 'google-chrome';
const dir = mkdtempSync(join(tmpdir(), 'analyze-'));
after(() => rmSync(dir, { recursive: true, force: true }));

function analyze(path, collect = collectFacts) {
  const html = readFileSync(new URL(path, import.meta.url), 'utf8');
  // Encoded, so the probe's own source doesn't match the markers it looks for.
  const source = Buffer.from(`return (${collect})()`).toString('base64');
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
  return collect === collectFacts ? { facts, kind: classify(facts).kind } : facts;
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

test('the EchoJobs list counts as jobs, unless its rows changed', () => {
  const { facts, kind } = analyze('pages/echojobs.html');
  assert.equal(kind, 'jobs');
  assert.equal(facts.nextDataJobs, 5);
  const refused = text => classify({ ...facts, nextDataJobs: null, text }).kind;
  assert.equal(refused('Failed to verify your browser\nCode 11'), 'blocked');
  assert.equal(refused('This request was blocked\n403 Forbidden'), 'blocked');
});

test('HTTP 429 is a block whatever the page shows', () => {
  const { facts } = analyze('pages/other.html');
  assert.equal(classify({ ...facts, httpStatus: 429 }).kind, 'blocked');
});

test('the structure report shows where the jobs are, without their contents', () => {
  const report = analyze('pages/structure.html', collectStructure);
  assert.deepEqual(report.jsonLdTypes, { ItemList: 1, JobPosting: 2 });
  assert.deepEqual(report.firstJobFields, ['@type', 'title']);
  assert.equal(report.dataAttributes['data-post'], 2);
  assert.equal(report.hasNextPageLink, true);
  assert.deepEqual(report.otherSites, { 'acme.example': 1 });
  assert.doesNotMatch(JSON.stringify(report), /Secret/);
});
