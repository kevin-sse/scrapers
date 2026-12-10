"""Test helpers: saved API responses served through a stub Http."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from scrapers.http import Http

FIXTURES = Path(__file__).parent / "fixtures"


def fixture(name: str) -> Any:
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


def fixture_text(name: str) -> str:
    return (FIXTURES / name).read_text(encoding="utf-8")


class StubHttp(Http):
    """Returns canned responses in order; records every request."""

    def __init__(self, responses: list[Any]) -> None:
        super().__init__(client=None, min_gap_s=0, sleep=lambda _s: None)
        self.responses = list(responses)
        self.requests: list[tuple[str, dict[str, str] | None]] = []
        self.redirects: dict[str, str] = {}
        self.bodies: list[dict[str, Any]] = []

    def get_json(self, url: str, params: dict[str, str] | None = None) -> Any:
        self.requests.append((url, dict(params) if params else None))
        if not self.responses:
            raise AssertionError(f"unexpected request {url} {params}")
        response = self.responses.pop(0)
        if isinstance(response, Exception):
            raise response
        return response

    def get_text(self, url: str, params: dict[str, str] | None = None) -> Any:
        return self.get_json(url, params)

    def post_json(self, url: str, body: dict[str, Any]) -> Any:
        self.bodies.append(dict(body))
        return self.get_json(url)

    def redirect_target(self, url: str) -> str | None:
        return self.redirects.get(url)
