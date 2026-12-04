"""Description signature: a 64-bit SimHash of the job description.

Similar texts give signatures that differ in few bits, so the merger can tell
"same posting text" without storing descriptions (D23). Every scraper must
compute it exactly like this.
"""

from __future__ import annotations

import hashlib
import html
import re

_TAG = re.compile(r"<[^>]+>")
_WORD = re.compile(r"[a-z0-9]+")


def text_of(description_html: str) -> str:
    """Plain lowercase text from HTML."""
    return html.unescape(_TAG.sub(" ", description_html)).lower()


def desc_sig(description_html: str) -> str:
    """16 lowercase hex chars, or "" when there is no text."""
    words = _WORD.findall(text_of(description_html))
    if not words:
        return ""
    shingles = [" ".join(words[i : i + 3]) for i in range(max(1, len(words) - 2))]
    weights = [0] * 64
    for shingle in shingles:
        h = int.from_bytes(hashlib.sha1(shingle.encode()).digest()[:8], "big")
        for bit in range(64):
            weights[bit] += 1 if (h >> bit) & 1 else -1
    value = 0
    for bit in range(64):
        if weights[bit] > 0:
            value |= 1 << bit
    return f"{value:016x}"


def distance(a: str, b: str) -> int | None:
    """Number of differing bits; None if either side is blank."""
    if not a or not b:
        return None
    return bin(int(a, 16) ^ int(b, 16)).count("1")
