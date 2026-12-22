"""Http pacing: rate-limited hosts are read slowly and a 429 waits as asked."""

from __future__ import annotations

import httpx
import pytest

from scrapers.http import MAX_RETRY_AFTER_S, RATE_LIMIT_WAIT_S, Http, HttpError


def http_with(statuses: list[tuple[int, dict[str, str]]]) -> tuple[Http, list[float]]:
    queue = list(statuses)

    def answer(_request: httpx.Request) -> httpx.Response:
        status, headers = queue.pop(0)
        return httpx.Response(status, headers=headers, json={"ok": True})

    waits: list[float] = []
    client = httpx.Client(transport=httpx.MockTransport(answer))
    return Http(client, min_gap_s=0, sleep=waits.append, host_gaps_s={"slow.test": 3.0}), waits


def test_429_waits_as_long_as_retry_after_asks() -> None:
    http, waits = http_with([(429, {"Retry-After": "7"}), (200, {})])
    assert http.get_json("https://api.test/jobs") == {"ok": True}
    assert waits == [7.0]


def test_429_without_retry_after_waits_the_default_and_longer_each_time() -> None:
    http, waits = http_with([(429, {}), (429, {"Retry-After": "9999"}), (429, {})])
    with pytest.raises(HttpError, match="HTTP 429"):
        http.get_json("https://api.test/jobs")
    assert waits == [RATE_LIMIT_WAIT_S, MAX_RETRY_AFTER_S * 2]


def test_listed_hosts_are_read_with_a_longer_gap() -> None:
    http, waits = http_with([(200, {})] * 4)
    http.get_json("https://slow.test/a")
    http.get_json("https://slow.test/b")
    http.get_json("https://api.test/a")
    http.get_json("https://api.test/b")
    assert len(waits) == 1 and 2.9 < waits[0] <= 3.0
