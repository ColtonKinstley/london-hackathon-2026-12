"""Serve the Tetris game, and relay its key presses to a viewer page.

    python3 games/tetris/serve.py            # http://localhost:5174
    open http://localhost:5174/keys.html      # the key viewer, in your own browser

The game page (index.html) posts each key event to /key; keys.html follows
them on /stream (server-sent events). Nothing is drawn on the game page, so
GI never sees the viewer. Listens on 127.0.0.1 only.
"""

import argparse
import json
import logging
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

log = logging.getLogger("tetris")

HERE = Path(__file__).resolve().parent
MAX_BODY = 1024
MAX_KEPT = 1000

_events: list[str] = []  # JSON lines, oldest first
_first_index = 0  # index of _events[0] among every event ever relayed
_cond = threading.Condition()


def publish(line: str) -> None:
    global _first_index
    with _cond:
        _events.append(line)
        if len(_events) > MAX_KEPT:
            drop = len(_events) - MAX_KEPT
            del _events[:drop]
            _first_index += drop
        _cond.notify_all()


class Handler(SimpleHTTPRequestHandler):
    def log_message(self, format, *args):
        log.debug("%s %s", self.address_string(), format % args)

    def do_POST(self):
        if self.path != "/key":
            self.send_error(404)
            return
        length = int(self.headers.get("Content-Length") or 0)
        if not 0 < length <= MAX_BODY:
            self.send_error(400)
            return
        try:
            ev = json.loads(self.rfile.read(length))
            line = json.dumps(
                {
                    "type": "up" if ev.get("type") == "up" else "down",
                    "key": str(ev.get("key", ""))[:32],
                    "code": str(ev.get("code", ""))[:32],
                    "repeat": bool(ev.get("repeat")),
                    "t": int(ev.get("t") or 0),
                }
            )
        except (ValueError, TypeError, AttributeError):
            self.send_error(400)
            return
        publish(line)
        log.debug("key %s", line)
        self.send_response(204)
        self.end_headers()

    def do_GET(self):
        if self.path != "/stream":
            super().do_GET()
            return
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        with _cond:
            nxt = _first_index + len(_events)  # only events from now on
        try:
            while True:
                with _cond:
                    _cond.wait_for(
                        lambda n=nxt: _first_index + len(_events) > n, timeout=15
                    )
                    start = max(nxt, _first_index)
                    batch = _events[start - _first_index :]
                    nxt = _first_index + len(_events)
                if batch:
                    self.wfile.write("".join(f"data: {e}\n\n" for e in batch).encode())
                else:
                    self.wfile.write(b": keep-alive\n\n")
                self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError):
            log.debug("viewer disconnected")


def main() -> None:
    p = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    p.add_argument("--port", type=int, default=5174)
    p.add_argument("--log-level", default="INFO")
    args = p.parse_args()
    logging.basicConfig(
        level=args.log_level.upper(), format="%(asctime)s %(levelname)s %(message)s"
    )

    server = ThreadingHTTPServer(
        ("127.0.0.1", args.port), partial(Handler, directory=str(HERE))
    )
    server.daemon_threads = True
    log.info(
        "Tetris at http://localhost:%d, keys at http://localhost:%d/keys.html",
        args.port,
        args.port,
    )
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        log.info("stopped")


if __name__ == "__main__":
    main()
