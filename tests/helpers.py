"""Test helpers: saved API responses served through a stub Http."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from scrapers.http import Http

FIXTURES = Path(__file__).parent / "fixtures"


def fixture(name: str) -> Any:
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


class StubHttp(Http):
    """Returns canned responses in order; records every request."""

    def __init__(self, responses: list[Any]) -> None:
        super().__init__(client=None, min_gap_s=0, sleep=lambda _s: None)
        self.responses = list(responses)
        self.requests: list[tuple[str, dict[str, str] | None]] = []

    def get_json(self, url: str, params: dict[str, str] | None = None) -> Any:
        self.requests.append((url, dict(params) if params else None))
        if not self.responses:
            raise AssertionError(f"unexpected request {url} {params}")
        response = self.responses.pop(0)
        if isinstance(response, Exception):
            raise response
        return response
