#!/usr/bin/env bash
# Copy the shared core into the merger repo (decision D10: copy until a package is worth it).
set -euo pipefail
here="$(cd "$(dirname "$0")/.." && pwd)"
target="${1:-$here/../merger}/src/merger/core"
sha="$(git -C "$here" rev-parse --short HEAD)"
mkdir -p "$target"
for f in "$here"/src/scrapers/core/*.py; do
  name="$(basename "$f")"
  { echo "# copied from scrapers@$sha (scrapers/scripts/sync_core.sh); edit there, not here"
    sed 's/\bscrapers\.core\b/merger.core/g' "$f"; } > "$target/$name"
done
echo "copied $(ls "$here"/src/scrapers/core/*.py | wc -l) files to $target"
