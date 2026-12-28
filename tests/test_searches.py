"""Per-title search counts and the warning when a search stops working."""

from __future__ import annotations

from typing import Any

import pytest
from helpers import StubHttp, fixture

from scrapers.core.criteria import Criteria, Rules
from scrapers.http import HttpError
from scrapers.searches import resume, summarize
from scrapers.sources.workable import Workable

RULES = Rules(Criteria(title_include=["fullstack", "backend engineer"], title_exclude=["lead"]))


def test_counts_every_title_and_updates_the_average() -> None:
    searched = {
        "fullstack": ["Fullstack Dev", "Lead Fullstack Dev", "Nurse"],
        "backend engineer": [],
    }
    before = "fullstack: 9 found, 6 fit, usual 6.0 · removed title: 9 found, 9 fit, usual 9.0"
    cell, warnings = summarize(["fullstack", "backend engineer"], searched, RULES, before)
    assert cell == (
        "fullstack: 3 found, 1 fit, usual 5.0 · backend engineer: 0 found, 0 fit, usual 0.0"
    )
    assert warnings == []


@pytest.mark.parametrize(
    ("titles", "usual", "warned"),
    [
        ([], "12.0", True),
        (["Nurse", "Driver"], "12.0", True),  # the site ignored the search text
        ([], "4.9", False),  # rare titles often have none
        (["Fullstack Dev"], "12.0", False),
    ],
)
def test_warns_when_a_usual_search_finds_nothing(
    titles: list[str], usual: str, warned: bool
) -> None:
    before = f"fullstack: 12 found, 12 fit, usual {usual}"
    _, warnings = summarize(["fullstack"], {"fullstack": titles}, RULES, before)
    assert bool(warnings) == warned


def test_unfinished_search_keeps_its_average_and_does_not_warn() -> None:
    before = "fullstack: 12 found, 12 fit, usual 12.0"
    cell, warnings = summarize(
        ["fullstack", "backend engineer"], {"backend engineer": []}, RULES, before
    )
    assert cell.startswith("fullstack: not reached, usual 12.0 · ")
    assert warnings == []
    again, _ = summarize(["fullstack"], {"fullstack": ["Fullstack"] * 12}, RULES, cell)
    assert again == "fullstack: 12 found, 12 fit, usual 12.0"


def test_rate_limited_search_is_left_out() -> None:
    page: Any = fixture("workable_page2.json")
    limited = HttpError("https://jobs.workable.com/api/v1/jobs", 429)
    result = Workable().fetch(StubHttp([page, limited]), {"queries": ["a", "b"]})
    assert [len(t) for t in result.searched.values()] == [len(page["jobs"])]


@pytest.mark.parametrize(
    ("states", "first"),
    [
        ("a: 1 found, 1 fit, usual 1.0 · b: 1 found, 1 fit, usual 1.0 · c: 0 found", "a"),
        ("a: 1 found · b: not reached · c: not reached, usual 3.0", "b"),
        ("a: not reached · b: 1 found · c: 1 found", "a"),
        ("a: 1 found · b: partly read, usual 9.0 · c: not reached", "b"),
        ("a: not reached · b: partly read · c: not reached", "c"),  # too long for one run
        ("", "a"),
    ],
)
def test_next_run_starts_where_the_last_one_stopped(states: str, first: str) -> None:
    order = resume(["a", "b", "c"], states)
    assert order[0] == first
    assert sorted(order) == ["a", "b", "c"]


def test_every_title_gets_its_turn_when_a_run_reaches_only_some() -> None:
    queries, cell, reached = list("abcdefg"), "", set()
    for _ in range(3):
        turn = resume(queries, cell)[:3]
        reached |= set(turn)
        cell, _ = summarize(queries, {q: [] for q in turn}, RULES, cell)
    assert reached == set(queries)


def test_a_search_stopped_part_way_is_marked() -> None:
    page: Any = fixture("workable_page1.json")
    limited = HttpError("https://jobs.workable.com/api/v1/jobs", 429)
    result = Workable().fetch(StubHttp([page, limited]), {"queries": ["a", "b"]})
    cell, _ = summarize(["a", "b"], result.searched, RULES, "", result.cut_off)
    assert cell == "a: partly read · b: not reached"
