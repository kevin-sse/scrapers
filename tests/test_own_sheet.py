"""The scraper sheet when another writer adds today's tab first."""

from __future__ import annotations

from collections.abc import Sequence

from scrapers.core.fake_sheets import FakeSheets
from scrapers.core.job import CONTRACT_HEADER
from scrapers.core.sheets import SheetsError
from scrapers.own_sheet import OwnSheet


class TabAddedElsewhere(FakeSheets):
    def add_tab(
        self, spreadsheet_id: str, title: str, header: Sequence[str], hidden: bool = False
    ) -> None:
        super().add_tab(spreadsheet_id, title, header, hidden)
        raise SheetsError(400, "A sheet with that name already exists")


def test_rows_go_to_a_tab_another_writer_just_added() -> None:
    client = TabAddedElsewhere()
    client.put_tab("OWN", "2026-12-07", [CONTRACT_HEADER])
    own = OwnSheet(client, "OWN")
    assert own.append_rows("2026-12-08", [("rr-1", {"job_id": "'rr-1"})]) == 1
    assert own.load_seen() == {"rr-1"}


def test_expire_empties_only_that_sites_old_rows_and_keeps_their_ids() -> None:
    fake = FakeSheets()
    header = ["job_id", "scraped_at", "job_site", "title", "company"]
    rows = [["suj-1", "x", "startupjobs", "Dev", "Acme"], ["rok-1", "x", "remoteok", "Dev", "Acme"]]
    for tab in ("2026-12-01", "2026-12-04"):
        fake.put_tab("own", tab, [header, *rows])
    own = OwnSheet(fake, "own")
    assert own.expire("startupjobs", "2026-11-01", "2026-12-01") == 1
    assert fake.grid("own", "2026-12-01")[1] == ["suj-1", "x", "startupjobs", "", ""]
    assert fake.grid("own", "2026-12-01")[2] == rows[1]
    assert fake.grid("own", "2026-12-04")[1:] == rows
    assert "suj-1" in own.load_seen()
    assert own.expire("startupjobs", "2026-11-01", "2026-12-01") == 0
