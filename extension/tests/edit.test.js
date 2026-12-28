import assert from 'node:assert/strict';
import { test } from 'node:test';

import { cellsFor } from '../edit.js';
import { filterTexts, searchAddress } from '../github.js';

const defaultCriteria = '{"title_include":["software engineer"],"title_exclude":["lead"]}';
const row = (criteria, site = 'jobright') => ({ site, criteria, defaultCriteria, lastRunAt: Date.parse('2026-12-27T10:00:00-06:00') });
const criteria = cells => (cells.criteria ? JSON.parse(cells.criteria) : cells.criteria);

test('searches are added and removed, and the rest of the cell stays', () => {
  const start = '{"max_age_days":3,"source":{"max_pages":2,"url":"https://a/1"}}';
  const two = cellsFor(row(start), { add: 'https://a/2' });
  assert.deepEqual(criteria(two), { max_age_days: 3, source: { max_pages: 2, url: ['https://a/1', 'https://a/2'] } });
  assert.throws(() => cellsFor(row(two.criteria), { add: 'https://a/1' }), /already/);
  assert.equal(criteria(cellsFor(row(two.criteria), { remove: 'https://a/1' })).source.url, 'https://a/2');
  assert.equal(cellsFor(row('{"source":{"url":"https://a/1"}}'), { remove: 'https://a/1' }).criteria, '');
});

test('titles are saved for one site or for all, and a mistake never reaches the sheet', () => {
  const own = cellsFor(row(''), { titles: { title_include: [' Data engineer ', '', 'data engineer'] } });
  assert.deepEqual(criteria(own), { title_include: ['data engineer'] }, 'title_exclude keeps following the default');
  assert.equal(cellsFor(row(own.criteria), { titles: { title_include: null, title_exclude: null } }).criteria, '');
  const all = cellsFor(row(defaultCriteria, '_default'), { titles: { title_exclude: ['intern'] } });
  assert.deepEqual(criteria(all), { title_include: ['software engineer'], title_exclude: ['intern'] });
  assert.throws(() => cellsFor(row(''), { titles: { title_include: [] } }), /at least one/);
  assert.throws(() => cellsFor(row(''), { titles: { title_include: ['re:('] } }), /bad regex/);
  assert.throws(() => cellsFor(row('{oops'), { titles: { title_include: ['x'] } }), /bad JSON/);
});

test('a new interval moves the next run', () => {
  const cells = cellsFor(row(''), { hours: 12 });
  assert.equal(cells.interval_hours, '12');
  assert.equal(Date.parse(cells.next_run_at.slice(1)), Date.parse('2026-12-27T22:00:00-06:00'));
  assert.throws(() => cellsFor(row(''), { hours: 0 }));
});

test('only a list of jobs on the site itself can be recorded', () => {
  assert.equal(searchAddress('builtin', 'https://builtin.com/jobs/remote?search=full+stack&page=3#x'), 'https://builtin.com/jobs/remote?search=full+stack');
  const filter = `https://jobs.accel.com/jobs?filter=${btoa('{"job_functions":["Design"]}')}`;
  assert.equal(searchAddress('accel', filter), filter);
  assert.deepEqual(filterTexts('filter', btoa('{"job_functions":["Design"]}')), ['Design']);
  for (const [site, url] of [
    ['builtin', 'https://builtin.com/job/engineer/1'],
    ['jobright', 'https://jobright.ai/jobs/info/1'],
    ['accel', 'https://jobs.khoslaventures.com/jobs'],
  ]) assert.throws(() => searchAddress(site, url), /not a/);
});
