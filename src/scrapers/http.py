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

    def get_json(self, url: str, params: dict[str, str] | None = None) -> Any:
        host = urlsplit(url).netloc
        for attempt in range(TRIES):
            self._wait_turn(host)
            try:
                r = self._client.get(url, params=params)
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
            try:
                return r.json()
            except ValueError:
                raise HttpError(url, r.status_code, "response is not JSON") from None
        raise AssertionError("unreachable")

    def close(self) -> None:
        self._client.close()
