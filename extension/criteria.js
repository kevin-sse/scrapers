// Same rules as src/scrapers/core/criteria.py and `keep` in run.py.
const SUFFIXES = new Set([
  'inc', 'llc', 'ltd', 'co', 'corp', 'corporation', 'company', 'gmbh', 'limited', 'plc', 'pbc',
  'sa', 'bv', 'ag',
]);
const NEGATIONS = new Set(['no', 'not', 'without', 'never', 'non', 'none', 'nor']);
const NEGATION_WINDOW = 3;
const ENTITIES = {
  amp: '&', lt: '<', gt: '>', quot: '"', apos: "'", nbsp: '\u00a0', ndash: '–', mdash: '—',
  lsquo: '‘', rsquo: '’', ldquo: '“', rdquo: '”', bull: '•', hellip: '…',
};

const straight = text => text.replace(/[“”]/g, '"').replace(/[‘’]/g, "'");
const normText = text => straight(text.toLowerCase()).replace(/[-./_\s]+/g, ' ').trim();

export function normCompany(name) {
  const words = name.toLowerCase().replace(/[^a-z0-9]+/g, ' ').split(' ').filter(Boolean);
  while (words.length && SUFFIXES.has(words.at(-1))) words.pop();
  return words.join(' ');
}

export function plainText(html) {
  return html
    .replace(/<[^>]+>/g, ' ')
    .replace(/&(?:#(\d+)|#x([\da-f]+)|([a-z]+));/gi, (all, dec, hex, name) => {
      if (name) return ENTITIES[name] ?? all;
      const code = dec ? Number(dec) : Number.parseInt(hex, 16);
      return code <= 0x10ffff ? String.fromCodePoint(code) : all;
    });
}

function compile(entry) {
  if (entry.startsWith('re:')) {
    try {
      return { regex: true, pattern: new RegExp(entry.slice(3), 'gi') };
    } catch (e) {
      throw new Error(`criteria: bad regex "${entry}": ${e.message}`);
    }
  }
  const phrase = normText(entry).replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  return phrase && { regex: false, pattern: new RegExp(`(?<![a-z0-9])${phrase}(?![a-z0-9])`, 'g') };
}

const compileAll = entries => entries.map(compile).filter(Boolean);
const matchesAny = (set, text) =>
  set.some(({ regex, pattern }) => (regex ? text : normText(text)).search(pattern) >= 0);

function negated(sentence, start, end) {
  const words = text => text.split(' ').map(w => w.replace(/[^a-z']/g, '')).filter(Boolean);
  const before = words(sentence.slice(0, start)).slice(-NEGATION_WINDOW);
  const after = words(sentence.slice(end)).slice(0, NEGATION_WINDOW);
  return (
    before.some(w => NEGATIONS.has(w) || w.endsWith("n't")) ||
    after.some(w => w === 'not' || w.endsWith("n't"))
  );
}

/** Like matchesAny, but "no clearance required" doesn't count as clearance. */
function affirmsAny(set, text) {
  for (const sentence of straight(text.toLowerCase()).split(/[.;!?\n]+|<[^>]+>/)) {
    const normalized = normText(sentence);
    const spans = [];
    for (const { regex, pattern } of set) {
      if (regex) {
        if (sentence.search(pattern) >= 0) return true;
        continue;
      }
      for (const m of normalized.matchAll(pattern)) spans.push([m.index, m.index + m[0].length]);
    }
    spans.sort((a, b) => a[0] - b[0] || a[1] - b[1]);
    const merged = [];
    for (const [start, end] of spans) {
      const last = merged.at(-1);
      if (last && start <= last[1]) last[1] = Math.max(last[1], end);
      else merged.push([start, end]);
    }
    if (merged.some(([start, end]) => !negated(normalized, start, end))) return true;
  }
  return false;
}

const isObject = v => typeof v === 'object' && v !== null && !Array.isArray(v);
const isTexts = v => Array.isArray(v) && v.every(t => typeof t === 'string');
const isBool = v => typeof v === 'boolean';
const MODES = ['remote', 'hybrid', 'onsite'];
const KEYS = {
  title_include: isTexts,
  title_exclude: isTexts,
  countries: isTexts,
  accept_worldwide: isBool,
  accept_unknown_country: isBool,
  work_modes: v => isTexts(v) && v.every(m => MODES.includes(m)),
  max_age_days: v => Number.isInteger(v) && v >= 0,
  companies_exclude: isTexts,
  flags: v => isObject(v) && Object.values(v).every(isTexts),
  drop_flags: isTexts,
  source: isObject,
};
const DEFAULTS = {
  title_exclude: [],
  countries: ['US'],
  accept_worldwide: true,
  accept_unknown_country: true,
  work_modes: ['remote'],
  max_age_days: 7,
  companies_exclude: [],
  flags: {},
  drop_flags: [],
  source: {},
};

export function parseCell(cell, label) {
  const text = straight(cell ?? '').trim();
  if (!text) return {};
  let value;
  try {
    value = JSON.parse(text);
  } catch (e) {
    throw new Error(`${label}: bad JSON (${e.message})`);
  }
  if (!isObject(value)) throw new Error(`${label}: must be a JSON object`);
  return value;
}

/**
 * Compiled rules from the `_default` cell and the site's cell; throws on a mistake in either.
 * Without `sourceKeys` the site's own options are not checked.
 */
export function resolve(defaultCell, siteCell, sourceKeys) {
  const c = {
    ...DEFAULTS,
    ...parseCell(defaultCell, 'criteria (_default)'),
    ...parseCell(siteCell, 'criteria'),
  };
  for (const [key, value] of Object.entries(c)) {
    if (!Object.hasOwn(KEYS, key)) throw new Error(`criteria: unknown key "${key}"`);
    if (!KEYS[key](value)) throw new Error(`criteria: wrong value for "${key}"`);
  }
  if (!c.title_include) throw new Error('criteria: missing key "title_include"');
  for (const key of Object.keys(c.source)) {
    if (sourceKeys && !sourceKeys.includes(key)) throw new Error(`criteria: unknown source key "${key}"`);
  }
  for (const flag of c.drop_flags) {
    if (!Object.hasOwn(c.flags, flag)) throw new Error(`criteria: drop_flags names unknown flag "${flag}"`);
  }
  return {
    ...c,
    include: compileAll(c.title_include),
    exclude: compileAll(c.title_exclude),
    flagSets: Object.entries(c.flags).map(([name, entries]) => [name, compileAll(entries)]),
    countrySet: new Set(c.countries.map(code => code.toUpperCase())),
    companySet: new Set(c.companies_exclude.map(normCompany)),
  };
}

export const titleOk = (rules, title) =>
  matchesAny(rules.include, title) && !matchesAny(rules.exclude, title);

export const flagsFor = (rules, text) =>
  rules.flagSets.filter(([, set]) => affirmsAny(set, text)).map(([name]) => name);

function placeOk(rules, { countries, worldwide }) {
  if (countries.some(code => rules.countrySet.has(code))) return true;
  if (worldwide && rules.accept_worldwide) return true;
  return !countries.length && !worldwide && rules.accept_unknown_country;
}

/** {reason, flags}: `reason` says why the job is dropped, '' when it is kept. */
export function judge(rules, job, today) {
  const drop = reason => ({ reason, flags: [] });
  if (!titleOk(rules, job.title)) return drop('title');
  if (rules.companySet.has(normCompany(job.company))) return drop('company');
  const ageDays = job.posted_at ? (Date.parse(today) - Date.parse(job.posted_at)) / 86_400_000 : 0;
  if (ageDays > rules.max_age_days) return drop(`older than ${rules.max_age_days} days`);
  if (!rules.work_modes.includes(job.work_mode ?? 'remote')) return drop('work mode');
  if (!placeOk(rules, job.place)) return drop('location');
  const flags = flagsFor(rules, `${job.title}\n${plainText(job.description)}`);
  const dropped = flags.filter(f => rules.drop_flags.includes(f));
  return dropped.length ? drop(dropped.join(', ')) : { reason: '', flags };
}
