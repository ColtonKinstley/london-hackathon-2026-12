#!/usr/bin/env bash
# Launch gi-remote on Google Street View and have GI drive along the road.
# Usage: street-view/drive.sh [lat] [lng] [heading] [minutes]
# Defaults: Whitehall, London, facing south toward Parliament, 15 minutes.
set -euo pipefail
LAT=${1:-51.5045}
LNG=${2:--0.1265}
HEADING=${3:-180}
MINUTES=${4:-15}
HERE=$(cd "$(dirname "$0")" && pwd)
URL="https://www.google.com/maps/@?api=1&map_action=pano&viewpoint=${LAT},${LNG}&heading=${HEADING}&pitch=0&fov=90"

if gi-remote status >/dev/null 2>&1; then
  echo "A gi-remote is already running. Stop it first (gi-remote quit), or switch it with:" >&2
  echo "  gi-remote open '$URL'" >&2
  exit 1
fi

# Run from the repository root so gi-remote finds the .env there.
cd "$HERE/.."
nohup gi-remote --web "$URL" --no-phone --max-minutes "$MINUTES" \
  --actions "$HERE/actions.json" --prompt "Move forward along the road" \
  > "$HERE/gi-remote.log" 2>&1 &
gi-remote wait ready --timeout 60
grep -m1 'GI API key' "$HERE/gi-remote.log" || true

gi-remote run --wait
echo "GI is driving. Watch: gi-remote screenshot now.jpg   Steer: gi-remote prompt \"Turn left\"   Stop: gi-remote quit"
