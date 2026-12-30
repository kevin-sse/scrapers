"""The run loop (scraper-contract.md, "Run, step by step")."""

from __future__ import annotations

import logging
import os
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

from scrapers import companies, discovery, theirstack
from scrapers.companies import ATS, Company, Registry
from scrapers.core.cells import parse_hyperlink
from scrapers.core.clock import parse_stamp, sheet_date, stamp
from scrapers.core.control import (
    SiteRow,
    is_due,
    read_scrapers_tab,
    sheet_id_from_url,
    write_site_status,
)
from scrapers.core.criteria import CriteriaError, Rules, norm_company, resolve
from scrapers.core.desc_sig import text_of
from scrapers.core.job import Job, row_cells
from scrapers.core.sheets import SheetsClient
from scrapers.http import Http, HttpError
from scrapers.own_sheet import OwnSheet
from scrapers.pacing import cells as pace_cells
from scrapers.pacing import measure
from scrapers.searches import resume, summarize
from scrapers.sources.a16z import A16z
from scrapers.sources.adzuna import Adzuna
from scrapers.sources.ashby import Ashby
from scrapers.sources.base import (
    FetchResult,
    FindsCompanySite,
    Source,
    board_list,
    combine,
    field_changes,
)
from scrapers.sources.builtin import BuiltIn
from scrapers.sources.djangojobs import DjangoJobs
from scrapers.sources.dynamitejobs import DynamiteJobs
from scrapers.sources.fourdayweek import FourDayWeek
from scrapers.sources.freshremoteroles import FreshRemoteRoles
from scrapers.sources.getro import BOARDS as GETRO_BOARDS
from scrapers.sources.greenhouse import BoardsFailed, Greenhouse
from scrapers.sources.greylock import Greylock
from scrapers.sources.himalayas import Himalayas
from scrapers.sources.hn import HackerNews
from scrapers.sources.jazzhr import JazzHR
from scrapers.sources.jobgether import Jobgether
from scrapers.sources.jobicy import Jobicy
from scrapers.sources.jobright import Jobright
from scrapers.sources.lever import Lever
from scrapers.sources.paylocity import Paylocity
from scrapers.sources.remotefirstjobs import RemoteFirstJobs
from scrapers.sources.remotely import Remotely
from scrapers.sources.remoteok import RemoteOK
from scrapers.sources.remoterocketship import RemoteRocketship
from scrapers.sources.remotive import Remotive
from scrapers.sources.simplify import Simplify
from scrapers.sources.startupjobs import StartupJobs
from scrapers.sources.topstartups import TopStartups
from scrapers.sources.venturefizz import VentureFizz
from scrapers.sources.whoshiringdevs import WhosHiringDevs
from scrapers.sources.workable import Workable
from scrapers.sources.workingnomads import WorkingNomads
from scrapers.sources.wwr import WeWorkRemotely

MAX_SITE_LOOKUPS = 20  # per site and run, for sources that ask once per company
log = logging.getLogger(__name__)

SCRAPER = "scrapers"
SOURCES: dict[str, Source] = {
    s.name: s
    for s in (
        Workable(),
        RemoteOK(),
        Remotive(),
        Himalayas(),
        Jobicy(),
        WorkingNomads(),
        WeWorkRemotely(),
        Greenhouse(),
        Lever(),
        Ashby(),
        RemoteRocketship(),
        BuiltIn(),
        Adzuna(),
        HackerNews(),
        Jobgether(),
        Jobright(),
        Simplify(),
        VentureFizz(),
        FourDayWeek(),
        RemoteFirstJobs(),
        A16z(),
        Greylock(),
        TopStartups(),
        DynamiteJobs(),
        DjangoJobs(),
        FreshRemoteRoles(),
        Remotely(),
        WhosHiringDevs(),
        StartupJobs(),
        JazzHR(),
        Paylocity(),
        *GETRO_BOARDS,
    )
}
ERROR_LIMIT = 300
# Days a site lets us keep its jobs (startup.jobs: refresh or delete within seven).
KEEP_DAYS = {"startupjobs": 6}
EXPIRE_LOOKBACK_DAYS = 30
MAX_BOARDS = 200  # boards polled per ATS site per run; the rest wait their turn


@dataclass
class SiteOutcome:
    site: str
    status: str
    counts: str = ""
    error: str = ""
    cells: dict[str, str] = field(default_factory=dict)  # pace and searches


iso = stamp
parse_iso = parse_stamp


def keep(job: Job, rules: Rules, today: Any) -> tuple[bool, list[str]]:
    """(keep?, flags) for one job under one site's rules."""
    if not rules.title_ok(job.title) or not rules.company_ok(job.company):
        return False, []
    if not rules.age_ok(job.posted_at, today) or not rules.mode_ok(job.work_mode):
        return False, []
    if not rules.location_ok(job.places):
        return False, []
    text = f"{job.title}\n{text_of(job.description_html)}"
    flags = list(dict.fromkeys([*job.flags, *rules.flags_for(text)]))
    if rules.dropped_by_flags(flags):
        return False, []
    return True, flags


def short(error: BaseException) -> str:
    return f"{type(error).__name__}: {error}"[:ERROR_LIMIT]


def run(
    client: SheetsClient,
    jobs_sheet_id: str,
    own_sheet_id: str,
    http: Http,
    tab_tz: ZoneInfo,
    now: datetime | None = None,
    only_site: str | None = None,
    dry_run: bool = False,
    force: bool = False,
    sources: dict[str, Source] | None = None,
) -> int:
    sources = sources if sources is not None else SOURCES
    now = now or datetime.now(UTC)
    today_tab = now.astimezone(tab_tz).date().isoformat()
    today_utc = sheet_date(now)

    control = read_scrapers_tab(client, jobs_sheet_id)
    rows = control.for_scraper(SCRAPER)
    if only_site:
        rows = [r for r in rows if r.site == only_site]
        if not rows:
            log.error("site %s has no row for scraper %s in the Scrapers tab", only_site, SCRAPER)
            return 1
    # Last, so a slow run of it holds up no other site.
    rows.sort(key=lambda r: r.site == theirstack.SITE)
    own = OwnSheet(client, own_sheet_id)
    # Status lives in each site's own row of the Scrapers tab.
    previous = {r.site: r.values for r in rows}
    # Discovery leaves a hiring system alone while its row is switched off.
    off = {r.site for r in control.for_scraper(SCRAPER) if not r.enabled} & set(ATS)
    seen = own.load_seen()
    outcomes: list[SiteOutcome] = []
    loaded: list[Registry] = []

    def registry() -> Registry:
        if not loaded:
            loaded.append(companies.load(client, own_sheet_id))
        return loaded[0]

    for row in rows:
        site = row.site
        prev = previous.get(site, {})
        source = sources.get(site)
        if site == discovery.SITE and not row.enabled:
            outcome = SiteOutcome(site, "disabled")
        elif site == discovery.SITE:
            outcome = _run_discovery(
                client,
                jobs_sheet_id,
                registry,
                http,
                {k: s for k, s in sources.items() if k not in off},
                row,
                control.default_criteria,
                prev,
                now,
                force,
            )
        elif site == theirstack.SITE:
            outcome = _run_theirstack(row, now, force, dry_run)
        elif source is None:
            outcome = SiteOutcome(site, "error", error=f"no adapter for site {site!r}")
        elif not row.enabled:
            outcome = SiteOutcome(site, "disabled")
        else:
            outcome = _run_site(
                source,
                row.interval_hours,
                force,
                row.criteria,
                control.default_criteria,
                prev,
                own,
                seen,
                now,
                today_utc,
                today_tab,
                http,
                dry_run,
                registry,
            )
        outcomes.append(outcome)
        log.info(
            "site=%s status=%s %s%s",
            site,
            outcome.status,
            outcome.counts,
            f" error={outcome.error}" if outcome.error else "",
        )
        if not dry_run:
            write_site_status(
                client,
                jobs_sheet_id,
                {site: status_values(outcome, now, today_tab, row.interval_hours, row.values)},
            )

    expired = True
    if not dry_run:
        # Also for a site that is off or not due: the limit runs from the day we fetched.
        for site, days in KEEP_DAYS.items():
            day = now.astimezone(tab_tz).date()
            first, last = day - timedelta(days=EXPIRE_LOOKBACK_DAYS), day - timedelta(days=days)
            try:
                if n := own.expire(site, first.isoformat(), last.isoformat()):
                    log.info("site=%s emptied %d rows older than %d days", site, n, days)
            except Exception as e:
                expired = False
                log.error("old rows of %s not emptied: %s", site, short(e))

    failed = [o for o in outcomes if o.status in ("error", "bad_criteria", "changed")]
    if loaded and not dry_run:
        try:
            companies.save(client, own_sheet_id, loaded[0])
        except Exception as e:
            log.error("company list not saved: %s", short(e))
            return 1
    return 1 if failed or not expired else 0


def _run_theirstack(row: SiteRow, now: datetime, force: bool, dry_run: bool) -> SiteOutcome:
    site = theirstack.SITE
    if not row.enabled:
        return SiteOutcome(site, "disabled")
    folder = os.environ.get(theirstack.DIR_VARIABLE, "")
    last = parse_iso(row.values.get("last_run_at", ""))
    # Without a folder this is a run on your own computer, which has no copy of it.
    if not folder or dry_run or (not force and not is_due(last, row.interval_hours, now)):
        return SiteOutcome(site, "skipped")
    try:
        sheet = sheet_id_from_url(row.sheet)
        if not sheet:
            raise RuntimeError("its row has no sheet link")
        return SiteOutcome(site, "ok", counts=theirstack.fetch(Path(folder), sheet))
    except Exception as e:
        return SiteOutcome(site, "error", error=short(e))


def _run_discovery(
    client: SheetsClient,
    jobs_sheet_id: str,
    registry: Callable[[], Registry],
    http: Http,
    sources: dict[str, Source],
    row: Any,
    default_criteria: str,
    prev: dict[str, str],
    now: datetime,
    force: bool,
) -> SiteOutcome:
    try:
        rules = resolve(default_criteria, row.criteria, discovery.OPTION_KEYS)
    except CriteriaError as e:
        return SiteOutcome(discovery.SITE, "bad_criteria", error=str(e)[:ERROR_LIMIT])
    last = parse_iso(prev.get("last_run_at", ""))
    if not force and not is_due(last, row.interval_hours, now):
        return SiteOutcome(discovery.SITE, "skipped")
    try:
        counts = discovery.discover(
            client,
            jobs_sheet_id,
            registry(),
            http,
            sources,
            rules,
            dict(rules.criteria.source),
            now,
        )
    except Exception as e:
        return SiteOutcome(discovery.SITE, "error", error=short(e))
    return SiteOutcome(discovery.SITE, "ok", counts=counts)


def _due_boards(site: str, options: dict[str, Any], reg: Registry, now: datetime) -> dict[str, str]:
    """This run's boards from `_companies`; boards still listed in the criteria move there."""
    for slug, name in board_list(options):
        reg.add(Company(site, slug, name, "", True, "criteria", iso(now)))
    budget = int(options.get("max_boards", MAX_BOARDS))
    return {c.slug: c.company for c in reg.due(site, now, budget)}


def _fetch(source: Source, http: Http, options: dict[str, Any]) -> FetchResult:
    """`source.url` may list several recorded searches; each is read on its own."""
    urls = options.get("url")
    if not isinstance(urls, list) or getattr(source, "takes_url_list", False):
        return source.fetch(http, options)
    if not urls:
        return source.fetch(http, {k: v for k, v in options.items() if k != "url"})
    return combine(source.fetch(http, options | {"url": u}) for u in dict.fromkeys(map(str, urls)))


def _record_boards(
    site: str, result: FetchResult, rules: Rules, reg: Registry, now: datetime
) -> None:
    matches = discovery.board_matches(result, rules)
    for slug, poll in result.boards.items():
        reg.record(site, slug, poll.status, len(poll.job_ids), matches.get(slug, 0), now)


def add_company_sites(source: FindsCompanySite, http: Http, jobs: list[Job]) -> None:
    """Fill missing company websites, one request per company, at most MAX_SITE_LOOKUPS."""
    found: dict[str, str] = {}
    for job in jobs:
        company = norm_company(job.company)
        if job.company_url or not company:
            continue
        if company not in found:
            if len(found) >= MAX_SITE_LOOKUPS:
                continue
            try:
                found[company] = source.company_site(http, job)
            except HttpError as e:
                if e.status not in (404, 410):  # refused or down: don't press on
                    log.warning("company websites stopped: %s", short(e))
                    return
                found[company] = ""
            except ValueError:
                found[company] = ""
        job.company_url = found[company]


def _run_site(
    source: Source,
    interval_h: float,
    force: bool,
    site_criteria: str,
    default_criteria: str,
    prev: dict[str, str],
    own: OwnSheet,
    seen: set[str],
    now: datetime,
    today_utc: Any,
    today_tab: str,
    http: Http,
    dry_run: bool,
    registry: Callable[[], Registry],
) -> SiteOutcome:
    site = source.name
    try:
        rules = resolve(default_criteria, site_criteria, source.option_keys)
    except CriteriaError as e:
        return SiteOutcome(site, "bad_criteria", error=str(e)[:ERROR_LIMIT])
    options = dict(rules.criteria.source)
    if "queries" in source.option_keys and "queries" not in options:
        # The titles we want are also what we search for, so a new title needs one edit.
        options["queries"] = rules.search_terms()
    titles = options.get("queries")
    titles = [str(t) for t in titles] if isinstance(titles, list) else []
    if titles:
        options["queries"] = resume(titles, prev.get("searches", ""))
    last = parse_iso(prev.get("last_run_at", ""))
    if not force and not is_due(last, interval_h, now):
        log.info("site=%s not due (every %g h)", site, interval_h)
        return SiteOutcome(site, "skipped")
    if site in ATS:
        reg = registry()
        options["boards"] = _due_boards(site, options, reg, now)
    try:
        result = _fetch(source, http, options)
    except BoardsFailed as e:
        _record_boards(site, e.result, rules, reg, now)
        return SiteOutcome(site, "error", error=short(e))
    except Exception as e:  # one site failing never stops the next
        return SiteOutcome(site, "error", error=short(e))
    if site in ATS:
        _record_boards(site, result, rules, reg, now)

    matched = 0
    new: list[tuple[Job, list[str]]] = []
    for job in result.jobs:
        ok, flags = keep(job, rules, today_utc)
        if not ok:
            continue
        matched += 1
        if job.job_id in seen:
            continue
        seen.add(job.job_id)
        new.append((job, flags))
    if isinstance(source, FindsCompanySite):
        add_company_sites(source, http, [job for job, _ in new])
    new_rows = [(job.job_id, row_cells(job, now, flags)) for job, flags in new]
    with_site = sum(1 for _, r in new_rows if r["company_url"])
    log.info("site=%s company websites %d of %d", site, with_site, len(new_rows))
    pace = measure(
        len(new_rows),
        now,
        last if prev.get("last_run_at") else None,
        prev.get("new_per_day", ""),
        prev.get("measured_h", ""),
        result.oldest_posted,
        result.complete,
    )
    counts = f"fetched {len(result.jobs)} · matched {matched} · new {len(new_rows)}"
    searches, warnings = summarize(
        titles, result.searched, rules, prev.get("searches", ""), result.cut_off
    )
    notes = [*warnings, *result.notes]
    if pace.gap:
        notes.append("feed window shorter than time since last fetch: jobs may be missed")
    missing, new_fields = field_changes(source, result)
    if new_fields:
        notes.append("new site fields: " + ", ".join(new_fields))
    changed = (
        "site changed: fields missing " + ", ".join(missing) + " (see architecture/sites)"
        if missing
        else ""
    )
    if notes:
        counts += " · " + " · ".join(notes)
    if dry_run:
        for _, row in new_rows:
            link = parse_hyperlink(row["title"])
            title = link[1] if link else row["title"].lstrip("'")
            rest = [row[k].lstrip("'") for k in ("company", "location", "posted_at")]
            company = parse_hyperlink(row["company"])
            if company:
                rest[0] = company[1]
            print(" | ".join([row["job_id"].lstrip("'"), title, *rest]))
        log.info("site=%s pace %s", site, pace_cells(pace))
        if searches:
            log.info("site=%s searches %s", site, searches)
        return SiteOutcome(site, "changed" if changed else "ok", counts=counts, error=changed)
    try:
        own.append_rows(today_tab, new_rows)
    except Exception as e:
        return SiteOutcome(site, "error", counts=counts, error=short(e))
    status = "changed" if changed else "ok"
    cells = pace_cells(pace) | ({"searches": searches} if searches else {})
    return SiteOutcome(site, status, counts=counts, error=changed, cells=cells)


def status_values(
    outcome: SiteOutcome,
    now: datetime,
    today_tab: str,
    interval_h: float,
    prev: dict[str, str] | None = None,
) -> dict[str, str]:
    """Status cells to write; cells left out keep their last value (e.g. last_run_at on a skip)."""
    if outcome.status == "skipped":
        # Not due: the last real status stays; only next_run_at follows a changed interval.
        last = parse_iso((prev or {}).get("last_run_at", ""))
        return {"next_run_at": iso(last + timedelta(hours=interval_h))} if last else {}
    values = {"status": outcome.status, "last_error": outcome.error}
    if outcome.status in ("ok", "error", "changed"):  # it fetched
        values["last_run_at"] = iso(now)
        # The Apps Script timer starts the next run from this cell; edit it to run sooner.
        values["next_run_at"] = iso(now + timedelta(hours=interval_h))
    if outcome.status in ("ok", "changed"):
        values["last_tab"] = today_tab
    if outcome.counts:
        values["last_counts"] = outcome.counts
    values.update(outcome.cells)  # measured only on a successful fetch
    return values
