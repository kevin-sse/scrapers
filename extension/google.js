// Read-only access to the sheets with the service account key.
const SCOPE = 'https://www.googleapis.com/auth/spreadsheets.readonly';
const TOKEN_URL = 'https://oauth2.googleapis.com/token';
const API = 'https://sheets.googleapis.com/v4/spreadsheets';
const ALGORITHM = { name: 'RSASSA-PKCS1-v1_5', hash: 'SHA-256' };
const TOKEN_LIFE_S = 3600;

const fromBase64 = text => Uint8Array.from(atob(text), c => c.charCodeAt(0));
const toBase64Url = bytes =>
  btoa(String.fromCharCode(...bytes)).replaceAll('+', '-').replaceAll('/', '_').replace(/=+$/, '');

function parseKeyText(text) {
  // Also takes the whole .env line, quotes included.
  let json = text.trim().replace(/^GOOGLE_CREDS_JSON=/, '').replace(/^(['"])(.*)\1$/s, '$2');
  if (!json.startsWith('{')) {
    try {
      json = new TextDecoder().decode(fromBase64(json.replace(/\s+/g, ''))).trim();
      json = json.replace(/^GOOGLE_CREDS_JSON=/, '').replace(/^(['"])(.*)\1$/s, '$2');
    } catch {
      throw new Error('The key is neither JSON nor base64.');
    }
  }
  try {
    return JSON.parse(json);
  } catch {
    // The parser's own message can quote part of the key.
    throw new Error('The key is not valid JSON.');
  }
}

/** {key, email} from the pasted key; `key` can sign but can't be read back out. */
export async function importKey(text) {
  const creds = parseKeyText(text);
  if (creds?.type !== 'service_account' || !creds.private_key || !creds.client_email) {
    throw new Error('This is not a Google service account key.');
  }
  const der = fromBase64(creds.private_key.replace(/-----[^-]+-----|\s+/g, ''));
  const key = await crypto.subtle.importKey('pkcs8', der, ALGORITHM, false, ['sign']);
  return { key, email: creds.client_email };
}

async function fetchToken({ key, email }) {
  const now = Math.floor(Date.now() / 1000);
  const encode = value => toBase64Url(new TextEncoder().encode(JSON.stringify(value)));
  const claims = { iss: email, scope: SCOPE, aud: TOKEN_URL, iat: now, exp: now + TOKEN_LIFE_S };
  const unsigned = `${encode({ alg: 'RS256', typ: 'JWT' })}.${encode(claims)}`;
  const signature = await crypto.subtle.sign(ALGORITHM, key, new TextEncoder().encode(unsigned));
  const res = await fetch(TOKEN_URL, {
    method: 'POST',
    body: new URLSearchParams({
      grant_type: 'urn:ietf:params:oauth:grant-type:jwt-bearer',
      assertion: `${unsigned}.${toBase64Url(new Uint8Array(signature))}`,
    }),
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(`Google refused the key: ${data.error_description ?? res.status}`);
  return data.access_token;
}

/** A Sheets reader: tabs(id) and get(id, ranges). */
export async function connect(account) {
  const token = await fetchToken(account);
  async function call(path) {
    const res = await fetch(`${API}/${path}`, { headers: { Authorization: `Bearer ${token}` } });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(`Google Sheets ${res.status}: ${data.error?.message ?? 'failed'}`);
    return data;
  }
  return {
    async tabs(id) {
      const data = await call(`${encodeURIComponent(id)}?fields=sheets.properties.title`);
      return data.sheets.map(s => s.properties.title);
    },
    async get(id, ranges) {
      if (!ranges.length) return [];
      const query = new URLSearchParams(ranges.map(r => ['ranges', r]));
      const data = await call(`${encodeURIComponent(id)}/values:batchGet?${query}`);
      return data.valueRanges.map(r => r.values ?? []);
    },
  };
}
