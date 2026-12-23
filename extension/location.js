// Same rules as src/scrapers/core/location.py, with its place names in places.json.
import names from './places.json' with { type: 'json' };

const OTHER = Object.keys(names.otherPlaces).sort((a, b) => b.length - a.length);

/** {mode, countries, worldwide} read from location text. */
export function classify(text) {
  const raw = text ?? '';
  const words = raw.toLowerCase().replaceAll('&', ' and ').replace(/[^a-z0-9#]+/g, ' ').trim();
  if (!words) return { mode: null, countries: [], worldwide: false };
  let rest = ` ${words} `;
  const has = phrase => rest.includes(` ${phrase} `);
  let mode = null;
  if (has('hybrid')) mode = 'hybrid';
  else if (names.remote.some(has)) mode = 'remote';
  else if (['on site', 'onsite', 'in office'].some(has)) mode = 'onsite';
  const worldwide = names.worldwide.some(has);

  const countries = new Set();
  for (const name of OTHER) {
    if (has(name)) {
      countries.add(names.otherPlaces[name]);
      rest = rest.replaceAll(` ${name} `, ' ');
    }
  }
  const stateCode = [...raw.matchAll(/,\s*([A-Z]{2})\b/g)].some(m => names.stateCodes.includes(m[1]));
  if (stateCode || names.usNames.some(has) || names.usStates.some(has)) countries.add('US');
  return { mode, countries: [...countries], worldwide };
}
