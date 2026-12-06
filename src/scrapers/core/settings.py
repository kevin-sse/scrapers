"""Settings from environment variables (and a local .env file when present).

Secrets are never logged or included in error messages.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

from scrapers.core.clock import SHEET_TZ


class SettingsError(RuntimeError):
    pass


def load_dotenv(path: Path = Path(".env")) -> None:
    """Set variables from a .env file without overriding real environment ones."""
    if not path.is_file():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "'\"":
            value = value[1:-1]
        os.environ.setdefault(key.strip(), value)


@dataclass(frozen=True)
class Settings:
    creds_info: dict[str, Any]
    jobs_sheet_id: str
    own_sheet_id: str
    tab_tz: ZoneInfo


def _require(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        raise SettingsError(f"missing setting {name}")
    return value


def load(need_own_sheet: bool = True) -> Settings:
    load_dotenv()
    raw = os.environ.get("GOOGLE_CREDS_JSON", "").strip()
    path = os.environ.get("GOOGLE_CREDS_FILE", "").strip()
    if raw:
        try:
            creds = json.loads(raw)
        except json.JSONDecodeError:
            raise SettingsError("GOOGLE_CREDS_JSON is not valid JSON") from None
    elif path:
        creds = json.loads(Path(path).read_text(encoding="utf-8"))
    else:
        raise SettingsError("missing setting GOOGLE_CREDS_JSON (or GOOGLE_CREDS_FILE)")
    if not isinstance(creds, dict) or creds.get("type") != "service_account":
        raise SettingsError("Google credentials are not a service-account key")
    return Settings(
        creds_info=creds,
        jobs_sheet_id=_require("JOBS_SPREADSHEET_ID"),
        own_sheet_id=_require("SHEET_ID") if need_own_sheet else "",
        tab_tz=ZoneInfo(os.environ.get("TAB_TZ", SHEET_TZ.key)),
    )
