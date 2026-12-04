"""Work mode and country from location text (design.md, "Location")."""

from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class Place:
    work_mode: str | None  # remote / hybrid / onsite / None (unknown)
    countries: frozenset[str]  # ISO codes, plus region codes such as "EU"
    worldwide: bool = False


US_STATES = {
    "alabama": "AL",
    "alaska": "AK",
    "arizona": "AZ",
    "arkansas": "AR",
    "california": "CA",
    "colorado": "CO",
    "connecticut": "CT",
    "delaware": "DE",
    "florida": "FL",
    "georgia": "GA",
    "hawaii": "HI",
    "idaho": "ID",
    "illinois": "IL",
    "indiana": "IN",
    "iowa": "IA",
    "kansas": "KS",
    "kentucky": "KY",
    "louisiana": "LA",
    "maine": "ME",
    "maryland": "MD",
    "massachusetts": "MA",
    "michigan": "MI",
    "minnesota": "MN",
    "mississippi": "MS",
    "missouri": "MO",
    "montana": "MT",
    "nebraska": "NE",
    "nevada": "NV",
    "new hampshire": "NH",
    "new jersey": "NJ",
    "new mexico": "NM",
    "new york": "NY",
    "north carolina": "NC",
    "north dakota": "ND",
    "ohio": "OH",
    "oklahoma": "OK",
    "oregon": "OR",
    "pennsylvania": "PA",
    "rhode island": "RI",
    "south carolina": "SC",
    "south dakota": "SD",
    "tennessee": "TN",
    "texas": "TX",
    "utah": "UT",
    "vermont": "VT",
    "virginia": "VA",
    "washington": "WA",
    "west virginia": "WV",
    "wisconsin": "WI",
    "wyoming": "WY",
    "district of columbia": "DC",
}
STATE_CODES = set(US_STATES.values())

# Longer names first so "latin america" wins over "america".
OTHER_PLACES = {
    "latin america": "LATAM",
    "south america": "LATAM",
    "latam": "LATAM",
    "europe": "EU",
    "emea": "EU",
    "european union": "EU",
    "apac": "APAC",
    "asia": "APAC",
    "united kingdom": "GB",
    "uk": "GB",
    "england": "GB",
    "scotland": "GB",
    "canada": "CA",
    "mexico": "MX",
    "brazil": "BR",
    "argentina": "AR",
    "colombia": "CO",
    "chile": "CL",
    "peru": "PE",
    "germany": "DE",
    "france": "FR",
    "spain": "ES",
    "portugal": "PT",
    "italy": "IT",
    "netherlands": "NL",
    "belgium": "BE",
    "ireland": "IE",
    "poland": "PL",
    "romania": "RO",
    "ukraine": "UA",
    "sweden": "SE",
    "norway": "NO",
    "denmark": "DK",
    "finland": "FI",
    "switzerland": "CH",
    "austria": "AT",
    "greece": "GR",
    "czech republic": "CZ",
    "czechia": "CZ",
    "hungary": "HU",
    "bulgaria": "BG",
    "serbia": "RS",
    "croatia": "HR",
    "turkey": "TR",
    "israel": "IL",
    "egypt": "EG",
    "india": "IN",
    "pakistan": "PK",
    "bangladesh": "BD",
    "philippines": "PH",
    "indonesia": "ID",
    "vietnam": "VN",
    "thailand": "TH",
    "malaysia": "MY",
    "singapore": "SG",
    "japan": "JP",
    "china": "CN",
    "south korea": "KR",
    "korea": "KR",
    "australia": "AU",
    "new zealand": "NZ",
    "south africa": "ZA",
    "nigeria": "NG",
    "kenya": "KE",
    "united arab emirates": "AE",
    "uae": "AE",
    "saudi arabia": "SA",
}
US_NAMES = (
    "united states of america",
    "united states",
    "north america",
    "americas",
    "america",
    "usa",
    "u s a",
    "u s",
    "us",
)
WORLDWIDE = ("worldwide", "anywhere", "global", "globally", "any location")
REMOTE = ("remote", "anywhere", "work from home", "wfh", "telecommute", "distributed")


def _norm(text: str) -> str:
    text = text.lower().replace("&", " and ")
    text = re.sub(r"[^a-z0-9#]+", " ", text)
    return f" {' '.join(text.split())} "


def _has(text: str, phrase: str) -> bool:
    return f" {phrase} " in text


def country_code(name: str) -> str | None:
    """ISO code for a country name as APIs spell it ("United States" → "US")."""
    t = _norm(name).strip()
    if t in ("united states", "united states of america", "usa", "us"):
        return "US"
    code = OTHER_PLACES.get(t)
    return code if code and len(code) == 2 else None


def classify(text: str) -> Place:
    raw = text or ""
    t = _norm(raw)
    if not t.strip():
        return Place(None, frozenset())
    mode: str | None = None
    if _has(t, "hybrid"):
        mode = "hybrid"
    elif any(_has(t, p) for p in REMOTE):
        mode = "remote"
    elif _has(t, "on site") or _has(t, "onsite") or _has(t, "in office"):
        mode = "onsite"

    worldwide = any(_has(t, p) for p in WORLDWIDE)
    countries: set[str] = set()
    rest = t
    for name in sorted(OTHER_PLACES, key=len, reverse=True):
        if _has(rest, name):
            countries.add(OTHER_PLACES[name])
            rest = rest.replace(f" {name} ", " ")
    if any(_has(rest, n) for n in US_NAMES) or any(_has(rest, s) for s in US_STATES):
        countries.add("US")
    # ", CA" style state codes, read from the raw text so "US" vs "us" doesn't matter.
    for code in re.findall(r",\s*([A-Z]{2})\b", raw):
        if code in STATE_CODES:
            countries.add("US")
    return Place(mode, frozenset(countries), worldwide)
