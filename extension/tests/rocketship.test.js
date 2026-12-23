// Every expected value here was written by the Python code (tests/extension_cases.py).
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';

import { flagsFor, judge, normCompany, resolve, titleOk } from '../criteria.js';
import { classify } from '../location.js';
import { OPTION_KEYS, SITE, parseJob } from '../rocketship.js';
import { HEADER, rowCells, stamp } from '../rows.js';

const load = name => JSON.parse(readFileSync(new URL(`pages/${name}`, import.meta.url)));
const cases = load('rules.json');

test('jobs are read, filtered and written as in Python', async () => {
  const { items, criteria, today, now, expected } = load('rocketship.json');
  const rules = resolve(JSON.stringify(criteria), '', []);
  const got = await Promise.all(items.map(parseJob).map(async job => {
    if (!job) return null;
    const { place, description, ...fields } = job;
    const { reason, flags } = judge(rules, job, today);
    const row = await rowCells(SITE, job, flags, new Date(now));
    assert.deepEqual(Object.keys(row), HEADER);
    return { ...fields, keep: !reason, flags, row };
  }));
  assert.deepEqual(got, expected);
});

test('titles, flags, companies and places match Python', () => {
  const rules = resolve(cases.default, '', []);
  for (const [title, ok] of cases.titles) assert.equal(titleOk(rules, title), ok, title);
  for (const [text, flags] of cases.flags) assert.deepEqual(flagsFor(rules, text), flags, text);
  for (const [utc, central] of cases.stamps) assert.equal(stamp(new Date(utc)), central);
  for (const [name, norm] of cases.companies) assert.equal(normCompany(name), norm, name);
  for (const [text, mode, countries, worldwide] of cases.places) {
    const place = classify(text);
    assert.deepEqual({ ...place, countries: place.countries.sort() }, { mode, countries, worldwide }, text);
  }
});

test('the same criteria cells are accepted and refused as in Python', () => {
  for (const [cell, ok] of cases.cells) {
    const run = () => resolve(cases.default, cell, OPTION_KEYS);
    if (ok) assert.doesNotThrow(run, cell);
    else assert.throws(run, /criteria/, cell);
  }
});
