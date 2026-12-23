"""The extension's copies of these rules must be updated when the rules change."""

from __future__ import annotations

import json

from extension_cases import files


def test_extension_cases_are_current() -> None:
    for path, data in files().items():
        saved = json.loads(path.read_text(encoding="utf-8"))
        assert saved == json.loads(json.dumps(data)), (
            f"{path.name} is out of date: run `python tests/extension_cases.py`, then "
            "`npm test` in extension/ and update its JavaScript"
        )
