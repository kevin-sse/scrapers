import assert from 'node:assert/strict';
import { test } from 'node:test';

import { getRun, setRun } from '../runs.js';

test('changes made at the same moment are all kept', async () => {
  const kept = {};
  const later = value => new Promise(resolve => setTimeout(resolve, 1, value));
  globalThis.chrome = {
    storage: { local: { get: key => later({ [key]: kept[key] }), set: async items => Object.assign(kept, await later(items)) } },
  };
  await Promise.all([setRun('a', { state: 'reading' }), setRun('a', { schedule: { active: true } })]);
  const { state, schedule } = await getRun('a');
  assert.deepEqual([state, schedule], ['reading', { active: true }]);
});
