"""URL cleanup and ATS (applicant tracking system) recognition.

Normalization follows AiRG's rules (AiRG architecture/job-sheet.md, "matching
the page the user opens"), so the merger and AiRG agree on when two URLs are
the same page.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from urllib.parse import parse_qsl, unquote, urlencode, urlsplit, urlunsplit

TRACKING_PARAMS = {
    "gh_src",
    "lever-source",
    "source",
    "src",
    "ref",
    "trk",
    "refid",
    "trackingid",
}
TRAILING_SUFFIXES = (
    "/apply/autofillwithresume",
    "/apply/applymanually",
    "/application",
    "/apply",
)
CAREERS_INDEX = ("/careers", "/jobs", "/join-us", "/open-positions")


def _is_tracking(name: str, host: str) -> bool:
    lowered = name.lower()
    if lowered.startswith("utm_") or lowered in TRACKING_PARAMS:
        return True
    # gh_jid is the job id on a company's own site; only noise on greenhouse.io.
    return lowered == "gh_jid" and host.endswith("greenhouse.io")


def clean(url: str) -> str | None:
    """Drop tracking parameters and the fragment; keep everything else as given.

    Returns None for anything that isn't an http(s) URL. Used for links written
    to sheets, so a user sees the real URL without tracking noise.
    """
    url = url.strip()
    try:
        parts = urlsplit(url)
    except ValueError:
        return None
    if parts.scheme.lower() not in ("http", "https") or not parts.netloc:
        return None
    host = parts.netloc.lower()
    query = [
        (k, v)
        for k, v in parse_qsl(parts.query, keep_blank_values=True)
        if not _is_tracking(k, host)
    ]
    return urlunsplit((parts.scheme.lower(), parts.netloc, parts.path, urlencode(query), ""))


def normalize(url: str) -> str | None:
    """Comparison key for a URL: same key = same page (AiRG's rules)."""
    cleaned = clean(url)
    if cleaned is None:
        return None
    parts = urlsplit(cleaned)
    host = parts.netloc.lower()
    host = host.removeprefix("www.")
    path = unquote(parts.path).rstrip("/")
    lowered = path.lower()
    for suffix in TRAILING_SUFFIXES:
        if lowered.endswith(suffix):
            path = path[: -len(suffix)]
            lowered = path.lower()
            break
    path = path.rstrip("/")
    query = urlencode(sorted(parse_qsl(parts.query, keep_blank_values=True)))
    return urlunsplit(("https", host, path, query, ""))


def path_segments(normalized: str) -> list[str]:
    return [s for s in urlsplit(normalized).path.split("/") if s]


def is_job_specific(normalized: str, company_url_normalized: str | None = None) -> bool:
    """True if the URL points at one job, not a company or careers page.

    Two path segments (acme.com/jobs/123), or one segment plus a query that
    names the job (indeed.com/viewjob?jk=abc). A bare careers index never counts.
    """
    if company_url_normalized and normalized == company_url_normalized:
        return False
    parts = urlsplit(normalized)
    segments = path_segments(normalized)
    if parts.query and segments:
        return True
    if len(segments) < 2:
        return False
    return not parts.path.lower().endswith(CAREERS_INDEX)


@dataclass(frozen=True)
class AtsRef:
    key: str  # e.g. "greenhouse/acme/4567"
    job_id: str  # the id every scraper and the merger use, e.g. "gh-acme-4567"


_UUID = r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}"
_SAFE = re.compile(r"[^A-Za-z0-9_-]")


def _safe(value: str) -> str:
    return _SAFE.sub("_", value)


def ats_ref(url: str, greenhouse_board: str | None = None) -> AtsRef | None:
    """Recognize an ATS posting URL (merger.md "ATS keys")."""
    cleaned = clean(url)
    if cleaned is None:
        return None
    parts = urlsplit(cleaned)
    host = parts.netloc.lower().removeprefix("www.")
    segs = [s for s in parts.path.split("/") if s]
    query = dict(parse_qsl(parts.query))

    if (
        host in ("boards.greenhouse.io", "job-boards.greenhouse.io")
        and len(segs) >= 3
        and segs[1] == "jobs"
        and segs[2].isdigit()
    ):
        board = segs[0].lower()
        return AtsRef(f"greenhouse/{board}/{segs[2]}", f"gh-{_safe(board)}-{segs[2]}")
    gh_jid = query.get("gh_jid", "")
    if gh_jid.isdigit():
        board = (greenhouse_board or "?").lower()
        if host.endswith("greenhouse.io") and segs:
            board = segs[0].lower()
        job_board = _safe(board) if board != "?" else "x"
        return AtsRef(f"greenhouse/{board}/{gh_jid}", f"gh-{job_board}-{gh_jid}")
    if (
        host in ("jobs.lever.co", "jobs.eu.lever.co")
        and len(segs) >= 2
        and re.fullmatch(_UUID, segs[1])
    ):
        uuid = segs[1].lower()
        return AtsRef(f"lever/{uuid}", f"lv-{uuid}")
    if host == "jobs.ashbyhq.com" and len(segs) >= 2 and re.fullmatch(_UUID, segs[1]):
        uuid = segs[1].lower()
        return AtsRef(f"ashby/{uuid}", f"ab-{uuid}")
    if host == "apply.workable.com" and len(segs) >= 3 and segs[1] == "j":
        code = segs[2].upper()
        return AtsRef(f"workable/{code}", f"wka-{_safe(code)}")
    if host == "jobs.smartrecruiters.com" and len(segs) >= 2 and segs[1].isdigit():
        return AtsRef(f"smartrecruiters/{segs[1]}", f"sr-{segs[1]}")
    m = re.fullmatch(r"([a-z0-9-]+)\.wd\d+\.myworkdayjobs\.com", host)
    if m and "job" in segs:
        last = segs[-1]
        req = re.search(r"_([A-Za-z0-9-]+)$", last)
        if req:
            tenant = m.group(1)
            return AtsRef(
                f"workday/{tenant}/{req.group(1)}", f"wd-{_safe(tenant)}-{_safe(req.group(1))}"
            )
    return None


def is_company_form(url: str, job_board_hosts: frozenset[str]) -> bool:
    """A link to the company's own posting: an ATS URL, or not a known job board."""
    if ats_ref(url) is not None:
        return True
    cleaned = clean(url)
    if cleaned is None:
        return False
    host = urlsplit(cleaned).netloc.lower().removeprefix("www.")
    return not any(host == h or host.endswith("." + h) for h in job_board_hosts)


JOB_BOARD_HOSTS = frozenset(
    {
        "remoteok.com",
        "remotive.com",
        "jobs.workable.com",
        "weworkremotely.com",
        "workingnomads.com",
        "jobicy.com",
        "himalayas.app",
        "remoterocketship.com",
        "linkedin.com",
        "indeed.com",
        "glassdoor.com",
        "wellfound.com",
        "builtin.com",
        "dice.com",
        "ziprecruiter.com",
        "freshremoteroles.com",
        "tryremotely.com",
        "whoshiringdevs.com",
        "startup.jobs",
        "echojobs.io",
    }
)

# Pages that say nothing about who the company is: job boards, ATS boards, social profiles.
NOT_COMPANY_HOSTS = JOB_BOARD_HOSTS | {
    # job boards
    "4dayweek.io",
    "adzuna.com",
    "builtinaustin.com",
    "builtinboston.com",
    "builtinchicago.org",
    "builtincolorado.com",
    "builtinla.com",
    "builtinnyc.com",
    "builtinseattle.com",
    "builtinsf.com",
    "dailyremote.com",
    "djangojobs.net",
    "dynamitejobs.com",
    "getro.com",
    "jobgether.com",
    "jobright.ai",
    "nodesk.co",
    "remotefirstjobs.com",
    "simplify.jobs",
    "theirstack.com",
    "topstartups.io",
    "venturefizz.com",
    "welcometothejungle.com",
    "ycombinator.com",
    # application systems
    "applytojob.com",
    "ashbyhq.com",
    "ats.rippling.com",
    "bamboohr.com",
    "breezy.hr",
    "greenhouse.io",
    "icims.com",
    "jobvite.com",
    "lever.co",
    "myworkdayjobs.com",
    "paylocity.com",
    "recruitee.com",
    "smartrecruiters.com",
    "teamtailor.com",
    "workable.com",
    # profiles
    "crunchbase.com",
    "facebook.com",
    "instagram.com",
    "lnkd.in",
    "twitter.com",
    "x.com",
    "youtube.com",
}


def company_site(url: str) -> str:
    """The link, cleaned, when it can be a company's own website; else ""."""
    cleaned = clean(url)
    if cleaned is None:
        return ""
    host = urlsplit(cleaned).netloc.lower().removeprefix("www.")
    if "." not in host or any(host == h or host.endswith("." + h) for h in NOT_COMPANY_HOSTS):
        return ""
    return cleaned
