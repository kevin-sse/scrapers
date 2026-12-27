"""Runs the TheirStack fetcher, whose code stays in the private `ts` repo.

The workflow checks that repo out and names the folder in THEIRSTACK_DIR. The fetcher
writes its own sheet; here it only gets started, and its result goes in the site's row.
This repo's run logs are public, so none of the fetcher's output is ever logged: the
details of each run are in the `_runs` tab of its sheet.
"""

from __future__ import annotations

import os
import re
import signal
import subprocess
from pathlib import Path

SITE = "theirstack"
DIR_VARIABLE = "THEIRSTACK_DIR"
TIME_LIMIT_S = 15 * 60
STOP_GRACE_S = 60
RESULT = re.compile(r"run: (added \d+ jobs|nothing new|today's budget is used up)")


def fetch(folder: Path, spreadsheet_id: str, time_limit_s: float = TIME_LIMIT_S) -> str:
    """What the run did, in a few words; raises RuntimeError when it failed."""
    python = folder / ".venv" / "bin" / "python"
    if not python.exists():
        raise RuntimeError("the ts repo was not checked out or installed")
    # Only what it needs, so it never sees this repo's other secrets.
    env = {k: os.environ[k] for k in ("PATH", "HOME", "GOOGLE_CREDS_JSON") if k in os.environ}
    env["GOOGLE_SPREADSHEET_ID"] = spreadsheet_id
    process = subprocess.Popen(
        [str(python), "-m", "src.main"],
        cwd=folder,
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    try:
        output, _ = process.communicate(timeout=time_limit_s)
    except subprocess.TimeoutExpired:
        # An interrupt lets it still record the credits it used; a kill would not.
        process.send_signal(signal.SIGINT)
        try:
            process.communicate(timeout=STOP_GRACE_S)
        except subprocess.TimeoutExpired:
            process.kill()
            process.communicate()
        raise RuntimeError(f"stopped after {time_limit_s / 60:g} minutes") from None
    if process.returncode:
        raise RuntimeError(f"exit code {process.returncode}; see the _runs tab of its sheet")
    found = RESULT.findall(output)
    return found[-1] if found else "finished"
