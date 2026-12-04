"""Criteria parsing, matching and location rules."""

from __future__ import annotations

import json
from datetime import date

import pytest

from scrapers.core.criteria import CriteriaError, PhraseSet, resolve
from scrapers.core.location import classify, country_code

DEFAULT = json.dumps(
    {
        "title_include": ["software engineer", "full stack", "backend engineer"],
        "title_exclude": ["staff", "manager", "intern"],
        "max_age_days": 7,
        "flags": {"clearance": ["security clearance"]},
    }
)


def rules(site: str = "", keys: tuple[str, ...] = ()):  # type: ignore[no-untyped-def]
    return resolve(DEFAULT, site, keys)


def test_title_matching() -> None:
    r = rules()
    assert r.title_ok("Senior Software Engineer")
    assert r.title_ok("Full-Stack Developer")
    assert r.title_ok("FULL.STACK dev")
    assert not r.title_ok("Staff Software Engineer")
    assert not r.title_ok("Engineering Manager, Software Engineer team")
    assert not r.title_ok("Data Scientist")


def test_whole_words() -> None:
    words = PhraseSet(["java", "go", "python", "c#", ".net", "node"])
    assert words.matches("We use JavaScript and Google Cloud") == []
    assert words.matches("Java, Go and Python") == ["java", "go", "python"]
    assert words.matches("C# and ASP.NET, Node.js") == ["c#", ".net", "node"]


def test_search_terms_follow_title_include() -> None:
    r = rules('{"title_include": ["data engineer", "re:^platform", " platform engineer "]}')
    assert r.search_terms() == ["data engineer", "platform engineer"]


def test_stack_and_min_interval_keys_are_gone() -> None:
    with pytest.raises(CriteriaError, match='unknown key "stack"'):
        rules('{"stack": ["python"]}')
    with pytest.raises(CriteriaError, match="moved to the interval_hours column"):
        rules('{"source": {"min_interval_hours": 5}}', ("queries",))


def test_regex_entries() -> None:
    r = resolve(json.dumps({"title_include": [r"re:\bsr\.? engineer\b"]}), "")
    assert r.title_ok("Sr. Engineer")
    with pytest.raises(CriteriaError, match="bad regex"):
        resolve(json.dumps({"title_include": ["re:("]}), "")


def test_site_replaces_default_keys() -> None:
    r = rules('{"title_include": ["designer"]}')
    assert r.title_ok("Product Designer")
    assert not r.title_ok("Software Engineer")
    assert r.criteria.title_exclude == ["staff", "manager", "intern"]


def test_curly_quotes() -> None:
    r = rules("{“max_age_days”: 3}")
    assert r.criteria.max_age_days == 3


@pytest.mark.parametrize(
    ("cell", "message"),
    [
        ('{"contries": ["US"]}', 'unknown key "contries"'),
        ('{"max_age_days": "7"}', "max_age_days"),
        ('{"work_modes": ["remotely"]}', "work_modes"),
        ("{not json", "bad JSON"),
        ("[1]", "must be a JSON object"),
        ('{"source": {"queries": ["x"]}}', 'unknown source key "queries"'),
        ('{"drop_flags": ["nope"]}', "unknown flag"),
    ],
)
def test_bad_criteria(cell: str, message: str) -> None:
    with pytest.raises(CriteriaError, match=message):
        rules(cell)


def test_source_keys_allowed_per_site() -> None:
    r = rules('{"source": {"queries": ["x"]}}', ("queries",))
    assert r.criteria.source == {"queries": ["x"]}


def test_missing_title_include() -> None:
    with pytest.raises(CriteriaError, match='missing key "title_include"'):
        resolve("{}", "")


def test_age_and_company() -> None:
    r = rules('{"companies_exclude": ["Acme Inc."]}')
    today = date(2026, 12, 4)
    assert r.age_ok(date(2026, 11, 27), today)
    assert not r.age_ok(date(2026, 11, 26), today)
    assert r.age_ok(None, today)
    assert not r.company_ok("ACME, LLC")
    assert r.company_ok("Acme Labs")


def test_flags_and_drop() -> None:
    r = rules('{"drop_flags": ["clearance"]}')
    flags = r.flags_for("Requires active Security Clearance")
    assert flags == ["clearance"]
    assert r.dropped_by_flags(flags)


@pytest.mark.parametrize(
    ("text", "mode", "countries", "worldwide"),
    [
        ("US Only", None, {"US"}, False),
        ("Remote - USA", "remote", {"US"}, False),
        ("Worldwide", None, set(), True),
        ("Anywhere in the world", "remote", set(), True),
        ("UK Only", None, {"GB"}, False),
        ("Europe", None, {"EU"}, False),
        ("Americas, LATAM, Canada, USA timezones", None, {"US", "LATAM", "CA"}, False),
        ("Austin, TX", None, {"US"}, False),
        ("Arlington, Virginia, United States", None, {"US"}, False),
        ("Hybrid - New York", "hybrid", {"US"}, False),
        ("Remote", "remote", set(), False),
        ("Latin America", None, {"LATAM"}, False),
        ("", None, set(), False),
    ],
)
def test_location(text: str, mode: str | None, countries: set[str], worldwide: bool) -> None:
    place = classify(text)
    assert (place.work_mode, set(place.countries), place.worldwide) == (mode, countries, worldwide)


def test_location_rules() -> None:
    r = rules()
    assert r.location_ok([classify("US Only")])
    assert r.location_ok([classify("Worldwide")])
    assert r.location_ok([classify("Remote")])  # unknown country accepted by default
    assert not r.location_ok([classify("UK Only")])
    assert r.location_ok([classify("UK Only"), classify("USA")])  # any location passes
    strict = rules('{"accept_worldwide": false, "accept_unknown_country": false}')
    assert not strict.location_ok([classify("Worldwide")])
    assert not strict.location_ok([classify("Remote")])
    assert strict.location_ok([classify("Remote, US")])


def test_modes() -> None:
    r = rules()
    assert r.mode_ok("remote")
    assert r.mode_ok(None)
    assert not r.mode_ok("hybrid")


def test_country_code() -> None:
    assert country_code("United States") == "US"
    assert country_code("Canada") == "CA"
    assert country_code("Narnia") is None


@pytest.mark.parametrize(
    ("text", "flagged"),
    [
        ("Active security clearance required.", True),
        ("No security clearance required.", False),
        ("Security clearance is not required for this role.", False),
        ("This role doesn't need a security clearance.", False),
        ("Clearance not required; remote OK.", False),
        ("Without a security clearance, you can still apply.", False),
        # Negation in another sentence doesn't cancel the requirement.
        ("Security clearance required. Not a contract role.", True),
        ("No relocation. Security clearance required.", True),
        ("<li>No visa sponsorship</li><li>Security clearance required</li>", True),
        ("Must hold TS/SCI, no exceptions.", True),
    ],
)
def test_negated_flag_phrases_do_not_count(text: str, flagged: bool) -> None:
    r = rules(json.dumps({"flags": {"clearance": ["security clearance", "clearance", "ts sci"]}}))
    assert (r.flags_for(text) == ["clearance"]) is flagged, text
