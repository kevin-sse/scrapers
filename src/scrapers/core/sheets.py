"""Google Sheets access behind a small interface, so tests can use a fake.

Talks to the Sheets REST API v4 directly. Retries 429, 5xx and connection
drops with exponential backoff, as Google's quota docs advise.
"""

from __future__ import annotations

import logging
import random
import time
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any, Literal, Protocol

import requests

log = logging.getLogger(__name__)

API = "https://sheets.googleapis.com/v4/spreadsheets"
SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]
Render = Literal["FORMATTED_VALUE", "FORMULA", "UNFORMATTED_VALUE"]
InputOption = Literal["RAW", "USER_ENTERED"]
MAX_TRIES = 6
TIMEOUT_S = 60
# Sheets quotas are per minute, so a 429 waits long enough for the next minute.
QUOTA_WAITS_S = (10, 20, 40, 60, 60)


class SheetsError(RuntimeError):
    def __init__(self, status: int, message: str) -> None:
        super().__init__(f"Sheets API {status}: {message}")
        self.status = status


@dataclass(frozen=True)
class TabInfo:
    title: str
    sheet_id: int
    rows: int
    cols: int
    hidden: bool = False


class SheetsClient(Protocol):
    def tabs(self, spreadsheet_id: str) -> list[TabInfo]: ...

    def get(
        self, spreadsheet_id: str, ranges: Sequence[str], render: Render = "FORMATTED_VALUE"
    ) -> list[list[list[str]]]: ...

    def append(
        self, spreadsheet_id: str, tab: str, rows: Sequence[Sequence[str]], option: InputOption
    ) -> None: ...

    def update(
        self,
        spreadsheet_id: str,
        data: Sequence[tuple[str, Sequence[Sequence[str]]]],
        option: InputOption,
    ) -> None: ...

    def clear(self, spreadsheet_id: str, ranges: Sequence[str]) -> None: ...

    def delete_row(self, spreadsheet_id: str, sheet_id: int, row: int) -> None: ...

    def add_tab(
        self, spreadsheet_id: str, title: str, header: Sequence[str], hidden: bool = False
    ) -> None: ...

    def insert_header_column(
        self, spreadsheet_id: str, sheet_id: int, index: int, name: str, hidden: bool = False
    ) -> None: ...


def _strings(values: Any) -> list[list[str]]:
    return [[str(v) if v is not None else "" for v in row] for row in (values or [])]


class GoogleSheets:
    """SheetsClient backed by the real API."""

    def __init__(self, creds_info: dict[str, Any]) -> None:
        from google.auth.transport.requests import AuthorizedSession
        from google.oauth2.service_account import Credentials

        creds = Credentials.from_service_account_info(creds_info, scopes=SCOPES)  # type: ignore[no-untyped-call]
        self._session = AuthorizedSession(creds)  # type: ignore[no-untyped-call]

    def _call(self, method: str, url: str, **kwargs: Any) -> Any:
        for attempt in range(MAX_TRIES):
            try:
                r = self._session.request(method, url, timeout=TIMEOUT_S, **kwargs)  # type: ignore[no-untyped-call]
            except (requests.ConnectionError, requests.Timeout) as e:
                if attempt == MAX_TRIES - 1:
                    raise SheetsError(0, f"connection failed: {type(e).__name__}") from e
                self._sleep(attempt)
                continue
            if r.status_code == 429 or r.status_code >= 500:
                if attempt == MAX_TRIES - 1:
                    raise SheetsError(r.status_code, _message(r))
                log.warning("sheets_retry: status=%s attempt=%s", r.status_code, attempt + 1)
                self._sleep(attempt, quota=r.status_code == 429)
                continue
            if r.status_code >= 400:
                raise SheetsError(r.status_code, _message(r))
            return r.json() if r.content else {}
        raise AssertionError("unreachable")

    @staticmethod
    def _sleep(attempt: int, quota: bool = False) -> None:
        base = QUOTA_WAITS_S[attempt] if quota else min(2**attempt, 32)
        time.sleep(base + random.random())

    def tabs(self, spreadsheet_id: str) -> list[TabInfo]:
        data = self._call("GET", f"{API}/{spreadsheet_id}", params={"fields": "sheets.properties"})
        out = []
        for s in data.get("sheets", []):
            p = s["properties"]
            g = p.get("gridProperties", {})
            out.append(
                TabInfo(
                    p["title"],
                    p["sheetId"],
                    g.get("rowCount", 0),
                    g.get("columnCount", 0),
                    bool(p.get("hidden", False)),
                )
            )
        return out

    def get(
        self, spreadsheet_id: str, ranges: Sequence[str], render: Render = "FORMATTED_VALUE"
    ) -> list[list[list[str]]]:
        if not ranges:
            return []
        data = self._call(
            "GET",
            f"{API}/{spreadsheet_id}/values:batchGet",
            params={
                "ranges": list(ranges),
                "valueRenderOption": render,
                "dateTimeRenderOption": "FORMATTED_STRING",
            },
        )
        return [_strings(v.get("values")) for v in data.get("valueRanges", [])]

    def append(
        self, spreadsheet_id: str, tab: str, rows: Sequence[Sequence[str]], option: InputOption
    ) -> None:
        from scrapers.core.table import quote_tab

        self._call(
            "POST",
            f"{API}/{spreadsheet_id}/values/{quote_tab(tab)}!A1:append",
            params={"valueInputOption": option, "insertDataOption": "INSERT_ROWS"},
            json={"values": [list(r) for r in rows]},
        )

    def update(
        self,
        spreadsheet_id: str,
        data: Sequence[tuple[str, Sequence[Sequence[str]]]],
        option: InputOption,
    ) -> None:
        if not data:
            return
        self._call(
            "POST",
            f"{API}/{spreadsheet_id}/values:batchUpdate",
            json={
                "valueInputOption": option,
                "data": [{"range": r, "values": [list(x) for x in v]} for r, v in data],
            },
        )

    def clear(self, spreadsheet_id: str, ranges: Sequence[str]) -> None:
        """Empty the cells of each range (formatting and the grid size stay)."""
        if ranges:
            self._call(
                "POST", f"{API}/{spreadsheet_id}/values:batchClear", json={"ranges": list(ranges)}
            )

    def add_tab(
        self, spreadsheet_id: str, title: str, header: Sequence[str], hidden: bool = False
    ) -> None:
        from scrapers.core.table import a1

        self._call(
            "POST",
            f"{API}/{spreadsheet_id}:batchUpdate",
            json={
                "requests": [
                    {
                        "addSheet": {
                            "properties": {
                                "title": title,
                                "hidden": hidden,
                                "gridProperties": {
                                    "columnCount": max(len(header), 26),
                                    "frozenRowCount": 1,
                                },
                            }
                        }
                    }
                ]
            },
        )
        self.update(spreadsheet_id, [(a1(title, row=1), [list(header)])], "RAW")

    def delete_row(self, spreadsheet_id: str, sheet_id: int, row: int) -> None:
        """Remove one row (1-based); the rows below move up."""
        where = {"sheetId": sheet_id, "dimension": "ROWS", "startIndex": row - 1, "endIndex": row}
        self._call(
            "POST",
            f"{API}/{spreadsheet_id}:batchUpdate",
            json={"requests": [{"deleteDimension": {"range": where}}]},
        )

    def insert_header_column(
        self, spreadsheet_id: str, sheet_id: int, index: int, name: str, hidden: bool = False
    ) -> None:
        # Insert + header in one batch, as AiRG does, so two writers never share a cell.
        column = {
            "sheetId": sheet_id,
            "dimension": "COLUMNS",
            "startIndex": index,
            "endIndex": index + 1,
        }
        hide = [
            {
                "updateDimensionProperties": {
                    "range": column,
                    "properties": {"hiddenByUser": True},
                    "fields": "hiddenByUser",
                }
            }
        ]
        self._call(
            "POST",
            f"{API}/{spreadsheet_id}:batchUpdate",
            json={
                "requests": [
                    {
                        "insertDimension": {
                            "range": {
                                "sheetId": sheet_id,
                                "dimension": "COLUMNS",
                                "startIndex": index,
                                "endIndex": index + 1,
                            },
                            "inheritFromBefore": index > 0,
                        }
                    },
                    {
                        "updateCells": {
                            "start": {"sheetId": sheet_id, "rowIndex": 0, "columnIndex": index},
                            "rows": [{"values": [{"userEnteredValue": {"stringValue": name}}]}],
                            "fields": "userEnteredValue",
                        }
                    },
                    *(hide if hidden else []),
                ]
            },
        )


def _message(r: requests.Response) -> str:
    try:
        return str(r.json().get("error", {}).get("message", ""))[:300]
    except ValueError:
        return r.text[:300]
