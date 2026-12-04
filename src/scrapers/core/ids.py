"""job_id rules (scraper-contract.md, "job_id")."""

from __future__ import annotations

import hashlib
import re

from scrapers.core.urls import normalize

_UNSAFE = re.compile(r"[^A-Za-z0-9_-]")


def make_id(prefix: str, source_id: str) -> str:
    """`<prefix>-<source id>` with only A-Z a-z 0-9 - _ kept."""
    return f"{prefix}-{_UNSAFE.sub('_', source_id.strip())}"


def url_id(prefix: str, url: str) -> str:
    """Fallback when the source has no id: SHA-1 of the normalized URL."""
    key = normalize(url) or url.strip()
    return f"{prefix}-{hashlib.sha1(key.encode()).hexdigest()[:12]}"
