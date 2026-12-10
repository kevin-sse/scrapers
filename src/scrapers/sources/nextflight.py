"""Read JSON objects out of a Next.js page's streamed data (`self.__next_f.push`).

App-router pages carry their server data as string chunks pushed into
`self.__next_f`; joined together they hold plain JSON objects.
"""

from __future__ import annotations

import json
import re
from typing import Any

_CHUNK = re.compile(r'self\.__next_f\.push\(\[1,("(?:[^"\\]|\\.)*")\]\)')


def payload(page_html: str) -> str:
    """All pushed string chunks, decoded and joined; ValueError when there are none."""
    chunks = _CHUNK.findall(page_html)
    if not chunks:
        raise ValueError("page changed: no Next.js page data")
    return "".join(json.loads(c) for c in chunks)


def object_at(data: str, marker: str) -> dict[str, Any]:
    """The JSON object that starts with `marker` (e.g. '{"initialData"')."""
    start = data.find(marker)
    if start < 0:
        raise ValueError(f"page changed: no {marker[:30]} in page data")
    try:
        found, _ = json.JSONDecoder().raw_decode(data, start)
    except json.JSONDecodeError as e:
        raise ValueError(f"page changed: bad page data ({e})") from e
    if not isinstance(found, dict):
        raise ValueError("page changed: page data is not an object")
    cleaned: dict[str, Any] = _unescape(found)
    return cleaned


def _unescape(value: Any) -> Any:
    """React writes strings that start with "$" as "$$" ("$$150K" means "$150K")."""
    if isinstance(value, str):
        return value[1:] if value.startswith("$$") else value
    if isinstance(value, list):
        return [_unescape(v) for v in value]
    if isinstance(value, dict):
        return {k: _unescape(v) for k, v in value.items()}
    return value
