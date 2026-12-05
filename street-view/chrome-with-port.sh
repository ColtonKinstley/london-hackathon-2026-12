#!/usr/bin/env bash
# A browser for gi-remote's --browser: Chrome as gi-remote starts it, with a
# debugging port added, on this computer only, so that inject.mjs can put
# hold-keys.js into the page. gi-remote's own connection to Chrome is
# untouched.
#
# The port lets any program on this computer control this one browser, which
# is gi-remote's own, with a profile apart from yours.
set -euo pipefail
PORT=${STREET_VIEW_CDP_PORT:-9339}
for CHROME in \
  "${STREET_VIEW_BROWSER:-}" \
  "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" \
  "/Applications/Chromium.app/Contents/MacOS/Chromium" \
  "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser" \
  "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge"; do
  [ -n "$CHROME" ] && [ -x "$CHROME" ] && exec "$CHROME" "$@" --remote-debugging-port="$PORT"
done
echo "chrome-with-port.sh: no Chrome, Chromium, Brave or Edge found; set STREET_VIEW_BROWSER" >&2
exit 1
