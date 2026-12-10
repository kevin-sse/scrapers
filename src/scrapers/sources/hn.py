"""Hacker News "Ask HN: Who is hiring?" posts as jobs (architecture/sites/hn.md).

Read through HN's official search API (Algolia), never the HN pages: YC's terms
forbid scraping the site, and the APIs are the access HN provides. One request
finds the threads, one per thread returns every post.
"""

from __future__ import annotations

import html
import re
from typing import Any

from scrapers.core.ids import make_id
from scrapers.core.job import Job
from scrapers.core.location import Place, classify
from scrapers.http import Http
from scrapers.sources.base import FetchResult, text, utc_date

SEARCH = "https://hn.algolia.com/api/v1/search_by_date"
ITEM = "https://hn.algolia.com/api/v1/items/{id}"
THREAD_PREFIX = "Ask HN: Who is hiring?"
PERMALINK = "https://news.ycombinator.com/item?id={id}"
DEFAULT_THREADS = 2  # this month's and last month's: late posts keep arriving
MAX_TITLE = 120
MAX_ROLES = 8
MAX_ROLE_LINE = 90

_TAG = re.compile(r"<[^>]+>")
_HREF = re.compile(r'href="([^"]+)"')
_ROLE = re.compile(
    r"\b(engineers?|developers?|programmers?|sre|devops|architects?|scientists?|"
    r"full.?stack|front.?end|back.?end|swe|software|ml|ai|data|platform|infra\w*|"
    r"mobile|ios|android|security|qa|designers?|managers?|lead|cto|founding)\b",
    re.I,
)
_ROLE_NOUN = re.compile(
    r"\b(engineers?|developers?|programmers?|sre|architects?|scientists?|designers?|"
    r"analysts?|researchers?)\b",
    re.I,
)
_MANY = re.compile(
    r"\b(multiple|various|several|many|all)\b.{0,12}\b(roles|positions|openings)\b|^roles$", re.I
)
_SENTENCE = re.compile(r"(we|our|you|i|if|this|the|as|in|at|for|join)\b", re.I)
_REQUIREMENT = re.compile(r"\b(experience|years?|yoe|familiar|knowledge|skills?)\b", re.I)
_BULLET = re.compile(r"^(?:\[\d+\]|[^\w$]+)\s*")  # "[2]", "++", "- " before a role
_NAME_END = re.compile(r"\s+(?:[-–—:]|is hiring\b|are hiring\b)", re.I)
MAX_COMPANY = 60
MIN_LISTED = 3  # "Senior Engineer, Platform" is one role; three or more parts is a list
_SEEKER = re.compile(r"\b(seeking work|seeking freelancer|looking for work)\b", re.I)
_SEPARATORS = (re.compile(r"\|"), re.compile(r"\s(?:–|—|--|<>|-)\s"))
_REMOTE = re.compile(r"\bremote\b", re.I)
_HYBRID = re.compile(r"\bhybrid\b", re.I)
_ONSITE = re.compile(r"\b(on-?site|in.?office|in.?person)\b", re.I)
_PAY = re.compile(r"[$€£]\s?\d|\d+\s?k\b|\bequity\b|\bsalary\b", re.I)
_PLACE = re.compile(
    r"\b(us|usa|u\.s\.|united states|americas?|north america|canada|europe|eu|uk|"
    r"emea|apac|worldwide|anywhere|global|timezones?|tz|est|pst|cet|utc)\b",
    re.I,
)
_CITY = re.compile(r"\b[A-Z][a-z]+(?: [A-Z][a-z]+)*, ?(?:[A-Z]{2}\b|[A-Z][a-z]+)")  # "Austin, TX"
_URLISH = re.compile(r"https?://|www\.|\.(?:com|ai|io|co|org|dev|net|app)\b", re.I)
_URLISH_WORD = re.compile(r"\S*(?:https?://|www\.)\S*\s*", re.I)
_NOISE = re.compile(r"\b(full.?time|part.?time|contract(?:or)?|intern(?:ship)?|visa|ft|pt)\b", re.I)
_NOT_PART_OF_NAME = re.compile(r"\s*\((?:[^)]*\b(?:yc|series|seed|funded)\b[^)]*)\)", re.I)


def threads(http: Http, count: int) -> list[dict[str, Any]]:
    """The newest `count` "Who is hiring?" threads, newest first (also used by discovery)."""
    data = http.get_json(
        SEARCH, {"tags": "story,author_whoishiring", "hitsPerPage": str(max(4, count * 3))}
    )
    hits = data.get("hits") or [] if isinstance(data, dict) else []
    found = [
        h for h in hits if isinstance(h, dict) and str(h.get("title", "")).startswith(THREAD_PREFIX)
    ]
    return found[:count]


def posts(http: Http, thread_id: object) -> list[dict[str, Any]]:
    item = http.get_json(ITEM.format(id=thread_id))
    kids = item.get("children") if isinstance(item, dict) else None
    if not isinstance(kids, list):
        raise ValueError("unexpected response: thread has no children list")
    return [k for k in kids if isinstance(k, dict)]


class HackerNews:
    name = "hn"
    option_keys = frozenset({"threads"})
    used_fields = frozenset({"id", "created_at", "text"})
    known_fields = frozenset(
        {"author", "children", "created_at_i", "options", "parent_id", "points"}
        | {"story_id", "title", "type", "url"}
    )

    def fetch(self, http: Http, options: dict[str, Any]) -> FetchResult:
        result = FetchResult(complete=True)  # each thread is read whole
        found = threads(http, int(options.get("threads", DEFAULT_THREADS)))
        if not found:
            raise ValueError("no 'Who is hiring?' thread found")
        for thread in found:
            for post in posts(http, thread.get("objectID")):
                result.saw(post, "created_at")
                result.jobs.extend(parse(post))
        result.notes.append(f"threads {len(found)}")
        return result


def _plain(fragment: str) -> str:
    return " ".join(html.unescape(_TAG.sub(" ", fragment)).split())


def header_fields(post_html: str) -> list[str]:
    """The post's first line, split on `|` (the thread's convention)."""
    first = _plain(re.split(r"<p>", post_html, maxsplit=1)[0])
    for sep in _SEPARATORS:  # "|" is the convention; some posts use dashes instead
        fields = [f for f in (x.strip() for x in sep.split(first)) if f]
        if len(fields) > 1:
            return fields
    return []  # no header: a reply, a job seeker or chatter, not a job post


def _is_mode(field: str) -> bool:
    return bool(_REMOTE.search(field) or _HYBRID.search(field) or _ONSITE.search(field))


def _mode(fields: list[str]) -> str | None:
    joined = " ".join(fields)
    if _REMOTE.search(joined):
        return "remote"  # "REMOTE or ONSITE (SF)": remote is allowed
    if _HYBRID.search(joined):
        return "hybrid"
    if _ONSITE.search(joined):
        return "onsite"
    return None


def split_roles(field: str) -> list[str]:
    """A header listing roles ("Backend, Frontend, SRE" or "A + B") becomes one title each."""
    top = re.sub(r"\([^)]*\)?", lambda m: m.group(0).replace(",", "\0"), field)  # keep "(A, B)"
    parts = [p.strip().replace("\0", ",") for p in re.split(r"\s[+&]\s|,|;", top) if p.strip()]
    if len(parts) >= MIN_LISTED or ((" + " in field or " & " in field) and len(parts) > 1):
        return [p for p in parts if len(p) <= MAX_ROLE_LINE][:MAX_ROLES]
    return [field]


def body_roles(post_html: str) -> list[str]:
    """Short lines after the header that name a role ("Senior Backend Engineer - $180k")."""
    lines = re.split(r"<p>|<br\s*/?>|\n|•|\u2022", post_html)[1:]
    out: list[str] = []
    for raw in lines:
        line = _BULLET.sub("", _plain(raw)).strip(" -–*:#")
        if (
            6 <= len(line) <= MAX_ROLE_LINE
            and _ROLE_NOUN.search(line)
            and not _SENTENCE.match(line)
            and not _REQUIREMENT.search(line)
            and not line.endswith(".")
        ):
            role = re.split(r"\s[-–(|\[]\s?|:\s", line, maxsplit=1)[0].strip()
            if _ROLE_NOUN.search(role) and role not in out:
                out.append(role)
    return out[:MAX_ROLES]


def parse(post: dict[str, Any]) -> list[Job]:
    """One job per role the post names (most name one)."""
    post_id = str(post.get("id") or "").strip()
    body = text(post.get("text"))
    if not post_id or not body:
        return []
    fields = header_fields(body)
    if not fields or _SEEKER.search(fields[0]):
        return []
    company = _NOT_PART_OF_NAME.sub("", fields[0]).strip() or fields[0]
    if len(company) > MAX_COMPANY or _URLISH.search(company):
        # Free-form first lines ("Acme – we build X", "https://acme.io Senior SWE").
        company = _NAME_END.split(_URLISH_WORD.sub("", company), maxsplit=1)[0].strip()[
            :MAX_COMPANY
        ]
    rest = [f for f in fields[1:] if not _URLISH.search(f)]
    pay = [f for f in rest if _PAY.match(f) or (_PAY.search(f) and not _ROLE.search(f))]
    roles = [f for f in rest if _ROLE.search(f) and not _is_mode(f) and f not in pay]
    places = [
        f
        for f in rest
        if f not in roles and f not in pay and (_is_mode(f) or _PLACE.search(f) or _CITY.search(f))
    ]
    other = [f for f in rest if f not in roles + places + pay and not _NOISE.fullmatch(f)]
    named = [r for r in roles if not _MANY.search(r)]
    titles = split_roles(named[0]) if named else []
    titles = titles or body_roles(body) or (roles or other or [company])[:1]
    location = " | ".join(places)
    mode = _mode(places or rest)
    permalink = PERMALINK.format(id=post_id)
    links = [
        u
        for u in (html.unescape(h) for h in _HREF.findall(body))
        if u.startswith("http") and "news.ycombinator.com" not in u
    ]
    job_url = links[0] if links else permalink
    place = classify(location)
    jobs = []
    for title in titles:
        # A post with several roles gets one row each; the role name keeps each id stable.
        suffix = "" if len(titles) == 1 else "-" + re.sub(r"[^a-z0-9]+", "-", title.lower())[:40]
        jobs.append(
            Job(
                site="hn",
                job_id=make_id("hn", post_id + suffix.rstrip("-")),
                title=title[:MAX_TITLE],
                job_url=job_url,
                apply_links=list(dict.fromkeys([job_url, permalink])),
                company=company,
                location=location,
                places=[Place(mode or place.work_mode, place.countries, place.worldwide)],
                work_mode=mode,
                posted_at=utc_date(post.get("created_at")),
                salary=" | ".join(pay),
                description_html=html.unescape(body),
            )
        )
    return jobs
