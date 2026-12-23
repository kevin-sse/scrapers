# scrapers

Collects jobs from free JSON job APIs (Greenhouse, Lever, Ashby, Workable,
SmartRecruiters, RemoteOK, Remotive, Himalayas) into this scraper's Google
Sheet, one tab per day. Runs on GitHub Actions, started by the Apps Script
timer when a site is due. What to keep, and how often each site is fetched
(`interval_hours`), is controlled from the Jobs sheet's `Scrapers` tab.

One of several scraper services; the system docs live in the `merger` repo
(`merger/architecture/system.md`).

- [architecture/design.md](architecture/design.md) — how it works
- [architecture/sources.md](architecture/sources.md) — site index, status, check frequency; one page per site in [architecture/sites/](architecture/sites/)
- [architecture/company-discovery.md](architecture/company-discovery.md) — how the Greenhouse/Lever/Ashby company list is found and kept fresh

- [extension/](extension/) — Chrome extension for sites with a bot check (being built, D44)

Status: step 1 built — `workable`, `remoteok`, `remotive`.

```bash
uv venv -p 3.12 .venv && uv pip install -r requirements-dev.txt && uv pip install --no-deps -e .
.venv/bin/python -m scrapers check              # print each site's resolved criteria
.venv/bin/python -m scrapers run --dry-run      # print new rows, write nothing
.venv/bin/python -m scrapers run [--site X]     # scrape into the sheet
.venv/bin/pytest -q && .venv/bin/ruff check src tests && .venv/bin/mypy src
```

Local runs read `.env` (git-ignored): `GOOGLE_CREDS_JSON`, `JOBS_SPREADSHEET_ID`,
`SHEET_ID`.
