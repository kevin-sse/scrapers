# json-api-scraper

Collects jobs from free JSON job APIs (Greenhouse, Lever, Ashby, Workable,
SmartRecruiters, RemoteOK, Remotive, Himalayas) into this scraper's Google
Sheet, one tab per day. Runs every 6 hours on GitHub Actions. What to keep is
controlled from the Links sheet's `Scrapers` tab.

One of several scraper services; the system docs live in the `merger` repo
(`merger/architecture/system.md`).

- [architecture/design.md](architecture/design.md) — how it works
- [architecture/sources.md](architecture/sources.md) — each API, field by field
- [architecture/company-discovery.md](architecture/company-discovery.md) — how the Greenhouse/Lever/Ashby company list is found and kept fresh

Status: architecture draft, no code yet.
