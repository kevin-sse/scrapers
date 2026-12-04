"""Criteria from the Jobs sheet's `Scrapers` tab (criteria.md)."""

from __future__ import annotations

import json
import re
from collections.abc import Iterable, Sequence
from datetime import date
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from scrapers.core.location import Place

CURLY = str.maketrans({"“": '"', "”": '"', "‘": "'", "’": "'"})
COMPANY_SUFFIXES = {
    "inc",
    "llc",
    "ltd",
    "co",
    "corp",
    "corporation",
    "company",
    "gmbh",
    "limited",
    "plc",
    "pbc",
    "sa",
    "bv",
    "ag",
}


class CriteriaError(ValueError):
    pass


def norm_text(text: str) -> str:
    """Lowercase; `-` `.` `/` `_` count as spaces; spaces collapse."""
    text = text.lower().translate(CURLY)
    text = re.sub(r"[-./_\s]+", " ", text)
    return text.strip()


SENTENCE_BREAK = re.compile(r"[.;!?\n]+|<[^>]+>")
NEGATION_BEFORE = {"no", "not", "without", "never", "non", "none", "nor"}
NEGATION_WINDOW = 3


def _words(text: str) -> list[str]:
    return [w for w in (re.sub(r"[^a-z']", "", w) for w in text.split()) if w]


class PhraseSet:
    """Phrases matched as whole words, or `re:` regular expressions."""

    def __init__(self, entries: Sequence[str]) -> None:
        self.phrases: list[tuple[str, re.Pattern[str], bool]] = []
        for entry in entries:
            if entry.startswith("re:"):
                try:
                    pattern = re.compile(entry[3:], re.IGNORECASE)
                except re.error as e:
                    raise CriteriaError(f"bad regex {entry!r}: {e}") from None
                self.phrases.append((entry, pattern, True))
            else:
                phrase = norm_text(entry)
                if not phrase:
                    continue
                pattern = re.compile(r"(?<![a-z0-9])" + re.escape(phrase) + r"(?![a-z0-9])")
                self.phrases.append((entry, pattern, False))

    def matches(self, text: str) -> list[str]:
        normalized = norm_text(text)
        hits = []
        for entry, pattern, is_regex in self.phrases:
            if pattern.search(text if is_regex else normalized):
                hits.append(entry)
        return hits

    def any(self, text: str) -> bool:
        return bool(self.matches(text))

    def any_affirmed(self, text: str) -> bool:
        """Like `any`, but a phrase said in the negative ("no clearance required") doesn't count.

        Checked per sentence: a negation word up to 3 words before the phrase, or
        `not`/`n't` up to 3 words after it. `re:` entries match as written.
        """
        for sentence in SENTENCE_BREAK.split(text.lower().translate(CURLY)):
            normalized = norm_text(sentence)
            spans: list[tuple[int, int]] = []
            for _, pattern, is_regex in self.phrases:
                if is_regex:
                    if pattern.search(sentence):
                        return True
                    continue
                spans += [(m.start(), m.end()) for m in pattern.finditer(normalized)]
            # "security clearance" also contains "clearance": judge the whole phrase once.
            merged: list[tuple[int, int]] = []
            for start, end in sorted(spans):
                if merged and start <= merged[-1][1]:
                    merged[-1] = (merged[-1][0], max(merged[-1][1], end))
                else:
                    merged.append((start, end))
            for start, end in merged:
                before = _words(normalized[:start])[-NEGATION_WINDOW:]
                after = _words(normalized[end:])[:NEGATION_WINDOW]
                negated = any(w in NEGATION_BEFORE or w.endswith("n't") for w in before) or any(
                    w == "not" or w.endswith("n't") for w in after
                )
                if not negated:
                    return True
        return False


def norm_company(name: str) -> str:
    words = re.sub(r"[^a-z0-9]+", " ", name.lower()).split()
    while words and words[-1] in COMPANY_SUFFIXES:
        words.pop()
    return " ".join(words)


WorkMode = Literal["remote", "hybrid", "onsite"]


def _remote_only() -> list[WorkMode]:
    return ["remote"]


class Criteria(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)

    title_include: list[str]
    title_exclude: list[str] = Field(default_factory=list)
    countries: list[str] = Field(default_factory=lambda: ["US"])
    accept_worldwide: bool = True
    accept_unknown_country: bool = True
    work_modes: list[WorkMode] = Field(default_factory=_remote_only)
    max_age_days: int = Field(default=7, ge=0)
    companies_exclude: list[str] = Field(default_factory=list)
    flags: dict[str, list[str]] = Field(default_factory=dict)
    drop_flags: list[str] = Field(default_factory=list)
    source: dict[str, Any] = Field(default_factory=dict)


class Rules:
    """Compiled criteria for one site."""

    def __init__(self, criteria: Criteria) -> None:
        self.criteria = criteria
        self.include = PhraseSet(criteria.title_include)
        self.exclude = PhraseSet(criteria.title_exclude)
        self.flag_sets = {name: PhraseSet(p) for name, p in criteria.flags.items()}
        self.countries = {c.upper() for c in criteria.countries}
        self.excluded_companies = {norm_company(c) for c in criteria.companies_exclude}

    def title_ok(self, title: str) -> bool:
        return self.include.any(title) and not self.exclude.any(title)

    def company_ok(self, company: str) -> bool:
        return norm_company(company) not in self.excluded_companies

    def age_ok(self, posted: date | None, today: date) -> bool:
        return posted is None or (today - posted).days <= self.criteria.max_age_days

    def mode_ok(self, work_mode: str | None) -> bool:
        if work_mode is None:
            return "remote" in self.criteria.work_modes
        return work_mode in self.criteria.work_modes

    def place_ok(self, place: Place) -> bool:
        if place.countries & self.countries:
            return True
        if place.worldwide and not place.countries:
            return self.criteria.accept_worldwide
        if place.worldwide and self.criteria.accept_worldwide:
            return True
        if not place.countries:
            return self.criteria.accept_unknown_country
        return False

    def location_ok(self, places: Iterable[Place]) -> bool:
        places = list(places)
        if not places:
            return self.criteria.accept_unknown_country
        return any(self.place_ok(p) for p in places)

    def flags_for(self, text: str) -> list[str]:
        return [name for name, s in self.flag_sets.items() if s.any_affirmed(text)]

    def search_terms(self) -> list[str]:
        """`title_include` phrases a site's search box can take (regex entries left out)."""
        return [
            t.strip() for t in self.criteria.title_include if t.strip() and not t.startswith("re:")
        ]

    def dropped_by_flags(self, flags: Iterable[str]) -> bool:
        return bool(set(flags) & set(self.criteria.drop_flags))


def _parse_cell(text: str, label: str) -> dict[str, Any]:
    text = (text or "").translate(CURLY).strip()
    if not text:
        return {}
    try:
        value = json.loads(text)
    except json.JSONDecodeError as e:
        raise CriteriaError(f"{label}: bad JSON ({e.msg} at line {e.lineno})") from None
    if not isinstance(value, dict):
        raise CriteriaError(f"{label}: must be a JSON object")
    return value


def resolve(default_cell: str, site_cell: str, source_keys: Iterable[str] = ()) -> Rules:
    """`_default` merged with the site's cell (site keys replace default keys)."""
    merged = _parse_cell(default_cell, "criteria (_default)")
    merged.update(_parse_cell(site_cell, "criteria"))
    try:
        criteria = Criteria.model_validate(merged)
    except ValidationError as e:
        err = e.errors()[0]
        where = ".".join(str(p) for p in err["loc"])
        if err["type"] == "extra_forbidden":
            raise CriteriaError(f'criteria: unknown key "{where}"') from None
        if err["type"] == "missing":
            raise CriteriaError(f'criteria: missing key "{where}"') from None
        raise CriteriaError(f"criteria: {where}: {err['msg']}") from None
    allowed = set(source_keys)
    for key in criteria.source:
        if key == "min_interval_hours":
            raise CriteriaError('criteria: "min_interval_hours" moved to the interval_hours column')
        if key not in allowed:
            raise CriteriaError(f'criteria: unknown source key "{key}"')
    unknown_flags = set(criteria.drop_flags) - set(criteria.flags)
    if unknown_flags:
        raise CriteriaError(f"criteria: drop_flags names unknown flag {sorted(unknown_flags)[0]!r}")
    return Rules(criteria)
