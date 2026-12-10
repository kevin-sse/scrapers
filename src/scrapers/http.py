"""HTTP for source APIs: timeouts, retries with backoff, polite per-host spacing."""

from __future__ import annotations

import random
import time
from typing import Any
from urllib.parse import urlsplit

import httpx

USER_AGENT = "scrapers/0.1 (job feed reader)"
MIN_GAP_S = 0.5
TRIES = 3
TIMEOUT_S = 30.0


class HttpError(RuntimeError):
    def __init__(self, url: str, status: int, detail: str = "") -> None:
        host = urlsplit(url).netloc
        super().__init__(f"{host}: HTTP {status}{' ' + detail if detail else ''}")
        self.status = status


class Http:
    def __init__(
        self,
        client: httpx.Client | None = None,
        min_gap_s: float = MIN_GAP_S,
        sleep: Any = time.sleep,
    ) -> None:
        self._client = client or httpx.Client(
            timeout=TIMEOUT_S, headers={"User-Agent": USER_AGENT}, follow_redirects=True
        )
        self._min_gap = min_gap_s
        self._last: dict[str, float] = {}
        self._sleep = sleep

    def _wait_turn(self, host: str) -> None:
        last = self._last.get(host)
        if last is not None:
            gap = time.monotonic() - last
            if gap < self._min_gap:
                self._sleep(self._min_gap - gap)
        self._last[host] = time.monotonic()

    def _get(
        self, url: str, params: dict[str, str] | None, body: dict[str, Any] | None = None
    ) -> httpx.Response:
        host = urlsplit(url).netloc
        for attempt in range(TRIES):
            self._wait_turn(host)
            try:
                if body is None:
                    r = self._client.get(url, params=params)
                else:
                    r = self._client.post(url, json=body)
            except httpx.TransportError as e:
                if attempt == TRIES - 1:
                    raise HttpError(url, 0, type(e).__name__) from e
                self._sleep(2**attempt + random.random())
                continue
            if r.status_code == 429 or r.status_code >= 500:
                if attempt == TRIES - 1:
                    raise HttpError(url, r.status_code)
                self._sleep(2**attempt + random.random())
                continue
            if r.status_code >= 400:
                raise HttpError(url, r.status_code)
            return r
        raise AssertionError("unreachable")

    def get_json(self, url: str, params: dict[str, str] | None = None) -> Any:
        r = self._get(url, params)
        try:
            return r.json()
        except ValueError:
            raise HttpError(url, r.status_code, "response is not JSON") from None

    def post_json(self, url: str, body: dict[str, Any]) -> Any:
        """For APIs that take a JSON body (and sites whose robots.txt disallows query URLs)."""
        r = self._get(url, None, body)
        try:
            return r.json()
        except ValueError:
            raise HttpError(url, r.status_code, "response is not JSON") from None

    def get_text(self, url: str, params: dict[str, str] | None = None) -> str:
        """An HTML page or XML feed, for sites without a JSON API."""
        return self._get(url, params).text

    def redirect_target(self, url: str) -> str | None:
        """Where a link-out URL points, read from its redirect without following it."""
        self._wait_turn(urlsplit(url).netloc)
        try:
            r = self._client.get(url, follow_redirects=False)
        except httpx.TransportError:
            return None
        return r.headers.get("location") if r.is_redirect else None

    def close(self) -> None:
        self._client.close()
