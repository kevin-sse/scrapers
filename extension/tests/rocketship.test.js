import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';

import { parseJob } from '../rocketship.js';

// `expected` was written by the Python parser for the same items.
const { items, expected } = JSON.parse(readFileSync(new URL('pages/rocketship.json', import.meta.url)));

test('jobs match what the Python parser produces', () => {
  assert.deepEqual(items.map(parseJob), expected);
});
