"""Command line: `python -m scrapers run [--site X] [--dry-run]`, `check` or `find-sites`."""

from __future__ import annotations

import argparse
import json
import logging
import sys

from scrapers import discovery, theirstack
from scrapers.core import settings as settings_mod
from scrapers.core.control import read_scrapers_tab
from scrapers.core.criteria import CriteriaError, resolve
from scrapers.core.sheets import GoogleSheets
from scrapers.find_sites import find_sites
from scrapers.http import Http
from scrapers.run import SCRAPER, SOURCES, run


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="scrapers")
    sub = parser.add_subparsers(dest="command", required=True)
    run_p = sub.add_parser("run", help="scrape enabled sites into the scraper sheet")
    run_p.add_argument("--site", help="run only this site, due or not")
    run_p.add_argument("--force", action="store_true", help="run every site, due or not")
    run_p.add_argument("--dry-run", action="store_true", help="print new rows; write nothing")
    sub.add_parser("check", help="print each site's resolved criteria")
    find_p = sub.add_parser("find-sites", help="list job sites we don't know yet; changes nothing")
    find_p.add_argument("--days", type=int, default=30, help="how far back to look for launches")
    args = parser.parse_args(argv)

    logging.basicConfig(
        level=logging.INFO, format="%(levelname)s %(name)s: %(message)s", stream=sys.stdout
    )
    # httpx logs every request URL at INFO; some carry API keys (Adzuna).
    logging.getLogger("httpx").setLevel(logging.WARNING)
    try:
        cfg = settings_mod.load(need_own_sheet=args.command == "run")
    except settings_mod.SettingsError as e:
        logging.error("%s", e)
        return 2
    client = GoogleSheets(cfg.creds_info)

    if args.command == "check":
        return check(client, cfg.jobs_sheet_id)
    if args.command == "find-sites":
        print(find_sites(client, cfg.jobs_sheet_id, args.days))
        return 0
    http = Http()
    try:
        return run(
            client,
            cfg.jobs_sheet_id,
            cfg.own_sheet_id,
            http,
            cfg.tab_tz,
            only_site=args.site or None,
            dry_run=args.dry_run,
            # Asking for one site by name means run it now.
            force=args.force or bool(args.site),
        )
    finally:
        http.close()


def check(client: GoogleSheets, jobs_sheet_id: str) -> int:
    control = read_scrapers_tab(client, jobs_sheet_id)
    bad = 0
    for row in control.for_scraper(SCRAPER):
        source = SOURCES.get(row.site)
        if row.site == discovery.SITE:
            keys = discovery.OPTION_KEYS
        else:
            keys = source.option_keys if source else frozenset()
        try:
            rules = resolve(control.default_criteria, row.criteria, keys)
        except CriteriaError as e:
            bad += 1
            print(f"{row.site}: ERROR {e}")
            continue
        state = "enabled" if row.enabled else "disabled"
        known = source or row.site in (discovery.SITE, theirstack.SITE)
        adapter = "" if known else " (no adapter in this scraper)"
        print(f"{row.site}: ok, {state}{adapter}")
        print(json.dumps(rules.criteria.model_dump(), indent=2))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
