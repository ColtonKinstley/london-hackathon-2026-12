#!/usr/bin/env bash
# Have GI drive Google Street View, as a gi-remote instance of its own (named
# "maps"), so it runs beside any other gi-remote.
# Usage: street-view/drive.sh [lat] [lng] [heading] [minutes]
# Defaults: Whitehall, London, facing south toward Parliament, 15 minutes.
set -euo pipefail
LAT=${1:-51.5045}
LNG=${2:--0.1265}
HEADING=${3:-180}
MINUTES=${4:-15}
export STREET_VIEW_CDP_PORT=${STREET_VIEW_CDP_PORT:-9339}
HERE=$(cd "$(dirname "$0")" && pwd)
GI="$HERE/../gi-instance"
URL="https://www.google.com/maps/@?api=1&map_action=pano&viewpoint=${LAT},${LNG}&heading=${HEADING}&pitch=0&fov=90"

if "$GI" maps status >/dev/null 2>&1; then
  "$GI" maps open "$URL"
else
  # GI's default keymap: it knows W, A, S, D from other games.
  nohup "$GI" maps --web "$URL" --browser "$HERE/chrome-with-port.sh" \
    --no-phone --max-minutes "$MINUTES" > "$HERE/gi-remote.log" 2>&1 &
  "$GI" maps wait ready --timeout 60
  grep -m1 'GI API key' "$HERE/gi-remote.log" || true
fi

# Keeps hold-keys.js in the page; it stops by itself when the browser goes.
if ! pgrep -f "inject.mjs" >/dev/null; then
  nohup node "$HERE/inject.mjs" > "$HERE/inject.log" 2>&1 &
  sleep 3
fi

"$GI" maps prompt "Walk forward"
"$GI" maps run --wait
cat <<EOF
GI is driving. With G=$GI:
  \$G maps screenshot now.jpg       look
  \$G maps prompt "Turn left"       steer
  \$G maps quit                     stop
Keys GI presses, live: http://127.0.0.1:5175
EOF
