#!/usr/bin/env bash
# Sync research packets from the Python source-of-truth into the web mirror.
#
# Usage: invoked by `npm run sync-packets` (and transitively by `npm run build`
# via the prebuild hook). Not meant to be run manually.
#
# Behavior:
#   1. Ensure web/data/ exists.
#   2. Clear out any stale *.json from web/data/ so deletions in research/
#      don't leave orphans behind.
#   3. Copy every *.json from research/ into web/data/, EXCEPT for known
#      non-packet artifacts (e.g., slug_aliases.json -- a generated mapping
#      file that lives next to packets but doesn't have the packet shape).
#
# Defensive note: web/src/lib/packets.ts also filters out anything in data/
# that lacks `ingredient.inci_name`, so even if a stray non-packet file slips
# through here the build won't crash. That filter exists because this script
# was a pure `cp ../research/*.json data/` for a long time, and slug_aliases
# eventually crashed the build. Both layers stay; redundancy is cheap.

set -euo pipefail

# Resolve to repo paths relative to this script (avoids depending on cwd).
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WEB_DIR="$(dirname "$SCRIPT_DIR")"
RESEARCH_DIR="$(dirname "$WEB_DIR")/research"
DATA_DIR="$WEB_DIR/data"

# Files in research/ that are NOT packets and must be excluded from the mirror.
# Add new artifacts here as they appear.
NON_PACKET_FILES=(
  "slug_aliases.json"
)

mkdir -p "$DATA_DIR"

# Clear stale *.json (preserves non-json files like .gitkeep if any).
rm -f "$DATA_DIR"/*.json

# Build a find expression that excludes the non-packet files.
exclude_args=()
for f in "${NON_PACKET_FILES[@]}"; do
  exclude_args+=(! -name "$f")
done

# Copy everything else.
find "$RESEARCH_DIR" -maxdepth 1 -name '*.json' "${exclude_args[@]}" \
  -exec cp {} "$DATA_DIR/" \;

# Optional sanity output -- visible during `npm run build`.
count=$(find "$DATA_DIR" -maxdepth 1 -name '*.json' | wc -l | tr -d ' ')
echo "sync-packets: $count packets mirrored to web/data/"
