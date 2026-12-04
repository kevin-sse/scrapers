"""URLs, ids, cells and the description signature."""

from __future__ import annotations

import pytest

from scrapers.core import cells
from scrapers.core.desc_sig import desc_sig, distance, text_of
from scrapers.core.ids import make_id, url_id
from scrapers.core.urls import ats_ref, clean, is_company_form, is_job_specific, normalize


@pytest.mark.parametrize(
    ("a", "b"),
    [
        ("https://www.Acme.com/jobs/1/", "http://acme.com/jobs/1"),
        ("https://acme.com/jobs/1?utm_source=x&ref=y#top", "https://acme.com/jobs/1"),
        ("https://jobs.lever.co/acme/abc/apply", "https://jobs.lever.co/acme/abc"),
        ("https://acme.com/jobs/1/application", "https://acme.com/jobs/1"),
        (
            "https://x.wd5.myworkdayjobs.com/en/job/NY/Eng_R1/apply/autofillWithResume",
            "https://x.wd5.myworkdayjobs.com/en/job/NY/Eng_R1",
        ),
        (
            "https://boards.greenhouse.io/acme/jobs/1?gh_jid=1",
            "https://boards.greenhouse.io/acme/jobs/1",
        ),
    ],
)
def test_normalize_matches_airg_rules(a: str, b: str) -> None:
    assert normalize(a) == normalize(b)


def test_gh_jid_kept_on_company_site() -> None:
    assert normalize("https://acme.com/careers?gh_jid=42") != normalize("https://acme.com/careers")


def test_non_http_rejected() -> None:
    assert clean("mailto:jobs@acme.com") is None
    assert normalize("javascript:alert(1)") is None


def test_job_specific() -> None:
    company = normalize("https://acme.com")
    assert is_job_specific(normalize("https://acme.com/jobs/123") or "", company)
    assert not is_job_specific(normalize("https://acme.com/careers") or "", company)
    assert not is_job_specific(normalize("https://acme.com/about/careers") or "", company)
    assert not is_job_specific(normalize("https://acme.com/jobs") or "", company)
    assert is_job_specific(normalize("https://www.indeed.com/viewjob?jk=abc") or "", company)
    assert is_job_specific(normalize("https://acme.com/careers?gh_jid=42") or "", company)
    assert not is_job_specific(normalize("https://acme.com/?utm_source=x") or "", company)


@pytest.mark.parametrize(
    ("url", "key", "job_id"),
    [
        ("https://boards.greenhouse.io/Acme/jobs/4567", "greenhouse/acme/4567", "gh-acme-4567"),
        (
            "https://job-boards.greenhouse.io/acme/jobs/4567?x=1",
            "greenhouse/acme/4567",
            "gh-acme-4567",
        ),
        ("https://acme.com/careers/job?gh_jid=4567", "greenhouse/?/4567", "gh-x-4567"),
        (
            "https://jobs.lever.co/Acme/0b8f6d6e-1111-2222-3333-444455556666/apply",
            "lever/0b8f6d6e-1111-2222-3333-444455556666",
            "lv-0b8f6d6e-1111-2222-3333-444455556666",
        ),
        (
            "https://jobs.ashbyhq.com/acme/0B8F6D6E-1111-2222-3333-444455556666",
            "ashby/0b8f6d6e-1111-2222-3333-444455556666",
            "ab-0b8f6d6e-1111-2222-3333-444455556666",
        ),
        ("https://apply.workable.com/acme/j/ab12cd/", "workable/AB12CD", "wka-AB12CD"),
        ("https://jobs.smartrecruiters.com/Acme/7441/", "smartrecruiters/7441", "sr-7441"),
        (
            "https://acme.wd5.myworkdayjobs.com/en-US/Careers/job/NY/Engineer_R-123",
            "workday/acme/R-123",
            "wd-acme-R-123",
        ),
    ],
)
def test_ats_refs(url: str, key: str, job_id: str) -> None:
    ref = ats_ref(url)
    assert ref is not None
    assert (ref.key, ref.job_id) == (key, job_id)


def test_not_ats() -> None:
    assert ats_ref("https://remoteok.com/remote-jobs/123") is None
    assert ats_ref("https://boards.greenhouse.io/acme") is None


def test_company_form() -> None:
    boards = frozenset({"remoteok.com", "linkedin.com"})
    assert is_company_form("https://boards.greenhouse.io/acme/jobs/1", boards)
    assert is_company_form("https://acme.com/jobs/1", boards)
    assert not is_company_form("https://www.linkedin.com/jobs/view/1", boards)
    assert not is_company_form("https://remoteok.com/remote-jobs/1", boards)


def test_ids() -> None:
    assert make_id("rok", "123") == "rok-123"
    assert make_id("x", "a/b:c") == "x-a_b_c"
    a = url_id("in", "https://acme.com/jobs/1?utm_source=a")
    b = url_id("in", "https://www.acme.com/jobs/1/?utm_source=b")
    assert a == b
    assert len(a) == len("in-") + 12


def test_cells() -> None:
    assert cells.text("2026-11-24") == "'2026-11-24"
    assert cells.text("") == ""
    assert cells.text("=SUM(1)") == "'=SUM(1)"
    link = cells.hyperlink('https://a.com/x?q="1"', 'Say "hi"')
    assert link == '=HYPERLINK("https://a.com/x?q=""1""", "Say ""hi""")'
    assert cells.parse_hyperlink(link) == ('https://a.com/x?q="1"', 'Say "hi"')
    assert cells.hyperlink(None, "Acme") == "'Acme"


def test_desc_sig_similarity() -> None:
    from helpers import fixture

    real = fixture("remotive.json")["jobs"][1]["description"]  # a real posting
    other = fixture("remotive.json")["jobs"][0]["description"]
    words = text_of(real).split()
    edited = " ".join([*words[:40], "changed", *words[41:]])
    a, b, c = desc_sig(real), desc_sig(edited), desc_sig(other)
    assert len(words) > 150, "fixture description too short to be realistic"
    assert len(a) == 16
    assert (distance(a, b) or 0) <= 6
    assert (distance(a, c) or 0) >= 20
    assert desc_sig("") == ""
    assert distance(a, "") is None
