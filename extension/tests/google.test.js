import assert from 'node:assert/strict';
import { generateKeyPairSync, verify } from 'node:crypto';
import { test } from 'node:test';

import { readSavedIds, readSite } from '../control.js';
import { connect, importKey } from '../google.js';

const { privateKey, publicKey } = generateKeyPairSync('rsa', { modulusLength: 2048 });
const creds = JSON.stringify({
  type: 'service_account',
  client_email: 'robot@example.com',
  private_key: privateKey.export({ type: 'pkcs8', format: 'pem' }),
});

test('the key is taken as JSON, base64 or an .env line, and cannot be read back', async () => {
  const base64 = text => Buffer.from(text).toString('base64');
  for (const text of [creds, base64(creds), `GOOGLE_CREDS_JSON='${creds}'`, base64(`'${creds}'\n`)]) {
    const { key, email } = await importKey(text);
    assert.equal(email, 'robot@example.com');
    assert.equal(key.extractable, false);
  }
});

test('a bad key is refused without repeating it', async () => {
  for (const text of ['{"private_key": "SECRET', 'SECRET!', '{"type": "user", "x": "SECRET"}']) {
    await assert.rejects(importKey(text), e => !e.message.includes('SECRET'));
  }
});

test('signs in read-only and reads a site and its saved ids', async t => {
  const tabs = ['2026-12-07', '2026-12-08', '_companies'];
  const values = {
    "'Scrapers'": [
      ['site', 'Criteria', 'sheet'],
      ['_default', '{"a":1}'],
      ['remoterocketship', '', 'https://docs.google.com/spreadsheets/d/OWN/edit'],
    ],
    "'2026-12-07'!1:1": [['title', 'job_id']],
    "'2026-12-08'!1:1": [['job_id']],
    "'2026-12-07'!B2:B": [['rr-1'], [], [' rr-2 ']],
    "'2026-12-08'!A2:A": [['rr-3']],
  };
  t.mock.method(globalThis, 'fetch', async (url, options) => {
    if (url.startsWith('https://oauth2.')) {
      const [head, claims, signature] = options.body.get('assertion').split('.');
      assert.ok(verify('sha256', `${head}.${claims}`, publicKey, Buffer.from(signature, 'base64url')));
      assert.match(JSON.parse(Buffer.from(claims, 'base64url')).scope, /spreadsheets\.readonly$/);
      return Response.json({ access_token: 'T' });
    }
    assert.equal(options.headers.Authorization, 'Bearer T');
    const { pathname, searchParams } = new URL(url);
    if (!pathname.endsWith(':batchGet')) {
      return Response.json({ sheets: tabs.map(title => ({ properties: { title } })) });
    }
    return Response.json({ valueRanges: searchParams.getAll('ranges').map(r => ({ values: values[r] })) });
  });
  const sheets = await connect(await importKey(creds));
  const site = await readSite(sheets, 'JOBS', 'remoterocketship');
  const interval = 6 * 3_600_000; // the default
  const schedule = { own: false, active: false, startedAt: null, status: '', counts: '', error: '', intervalMs: interval, lastRunAt: null, nextRunAt: interval };
  assert.deepEqual(site, { defaultCriteria: '{"a":1}', criteria: '', sheet: 'OWN', ...schedule });
  assert.deepEqual([...(await readSavedIds(sheets, 'OWN'))], ['rr-1', 'rr-2', 'rr-3']);
  await assert.rejects(readSite(sheets, 'JOBS', 'nope'), /no "nope" row/);
});
