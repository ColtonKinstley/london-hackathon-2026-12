#!/usr/bin/env bash
# Serve Street View Drive and have GI drive it, as a gi-remote instance of
# its own (named "maps"), so it runs beside any other gi-remote.
# Usage: street-view/drive.sh [lat] [lng] [heading] [minutes]
# Defaults: Whitehall, London, facing south toward Parliament, 15 minutes.
# Needs GOOGLE_MAPS_API_KEY: see street-view/README.md.
set -euo pipefail
LAT=${1:-51.5045}
LNG=${2:--0.1265}
HEADING=${3:-180}
MINUTES=${4:-15}
PORT=${STREET_VIEW_PORT:-5180}
HERE=$(cd "$(dirname "$0")" && pwd)
GI="$HERE/../gi-instance"
URL="http://127.0.0.1:${PORT}/?lat=${LAT}&lng=${LNG}&heading=${HEADING}"

if ! curl -s -o /dev/null "http://127.0.0.1:${PORT}/"; then
  nohup python3 "$HERE/serve.py" --port "$PORT" > "$HERE/serve.log" 2>&1 &
  sleep 1
fi

if "$GI" maps status >/dev/null 2>&1; then
  "$GI" maps open "$URL"
else
  # GI's default keymap: it knows W, A, S, D and the mouse from other games.
  nohup "$GI" maps --web "$URL" --no-phone --max-minutes "$MINUTES" \
    > "$HERE/gi-remote.log" 2>&1 &
  "$GI" maps wait ready --timeout 60
  grep -m1 'GI API key' "$HERE/gi-remote.log" || true
fi

"$GI" maps prompt "Walk forward along the road"
"$GI" maps run --wait
cat <<EOF
GI is driving. With G=$GI:
  \$G maps screenshot now.jpg       look
  \$G maps prompt "Turn left"       steer
  \$G maps quit                     stop GI
  pkill -f street-view/serve.py    stop the page's server
EOF
