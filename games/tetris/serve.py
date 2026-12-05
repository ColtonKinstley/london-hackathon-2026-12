"""Serve the Tetris game, log what happens on its page, and relay key presses to a viewer.

    python3 games/tetris/serve.py --log-file tetris.log
    open http://localhost:5174/keys.html      # the key viewer, in your own browser

The game page (index.html, through keylog.js) posts every key event, page
load and close, error, visibility change and a once-a-second heartbeat to
/event. They are logged here, and keys.html follows them on /stream
(server-sent events). Nothing is drawn on the game page, so GI never sees the
viewer. A page that stops sending heartbeats without closing (a crashed or
hung tab, or a window gone) is warned about. Listens on 127.0.0.1 only.

Logging: INFO has page loads and closes, game start and game over, viewer
connections and silent pages; WARNING has page errors, closes and lost
heartbeats; DEBUG adds every key, heartbeat and request.
"""

import argparse
import json
import logging
import threading
import time
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

log = logging.getLogger("tetris")

HERE = Path(__file__).resolve().parent
MAX_BODY = 8192
MAX_KEPT = 1000
SILENT_AFTER = 5.0  # seconds without a heartbeat before a page counts as gone

_events: list[str] = []  # JSON lines for the viewer, oldest first
_first_index = 0  # index of _events[0] among every event ever relayed
_cond = threading.Condition()

# Per page load (keylog.js session id): last heartbeat time, last state, closed or not.
_pages: dict[str, dict] = {}
_pages_lock = threading.Lock()


def publish(ev: dict) -> None:
    """Hand an event to every viewer."""
    global _first_index
    line = json.dumps(ev)
    with _cond:
        _events.append(line)
        if len(_events) > MAX_KEPT:
            drop = len(_events) - MAX_KEPT
            del _events[:drop]
            _first_index += drop
        _cond.notify_all()


def _clip(value, n: int = 200) -> str:
    return str(value if value is not None else "")[:n]


def _fmt_state(s: dict | None) -> str:
    if not isinstance(s, dict):
        return "-"
    return (
        f"playing={s.get('playing')} score={s.get('score')} rows={s.get('rows')} "
        f"visibility={s.get('visibility')} focused={s.get('focused')} "
        f"fps={s.get('fps', '-')} size={s.get('width')}x{s.get('height')}"
    )


def record(ev: dict, client: str) -> None:
    """Log one page event, keep track of the page, and pass it on to viewers."""
    kind = _clip(ev.get("type"), 32)
    session = _clip(ev.get("session"), 16) or "?"
    state = ev.get("state") if isinstance(ev.get("state"), dict) else None
    now = time.monotonic()

    with _pages_lock:
        page = _pages.setdefault(
            session, {"first": now, "closed": False, "silent": False}
        )
        page["last"] = now
        if state:
            page["state"] = state
        was_silent = page["silent"]
        page["silent"] = False

    if was_silent and kind != "pagehide":
        log.warning(
            "page %s is back after going silent: %s", session, _fmt_state(state)
        )

    if kind in ("down", "up"):
        log.debug(
            "page %s key %s %s%s",
            session,
            kind,
            _clip(ev.get("code"), 32),
            " (repeat)" if ev.get("repeat") else "",
        )
        publish(
            {
                "type": kind,
                "key": _clip(ev.get("key"), 32),
                "code": _clip(ev.get("code"), 32),
                "repeat": bool(ev.get("repeat")),
                "t": ev.get("t"),
            }
        )
        return

    if kind == "heartbeat":
        log.debug("page %s heartbeat: %s", session, _fmt_state(state))
        fps = state.get("fps") if state else None
        if state and state.get("playing") and fps == 0:
            log.warning(
                "page %s is playing but drew 0 frames in the last second: %s",
                session,
                _fmt_state(state),
            )
        return

    if kind == "load":
        log.info(
            "page %s loaded from %s: %s | %s",
            session,
            client,
            _fmt_state(state),
            _clip(ev.get("userAgent")),
        )
        msg = "page loaded"
    elif kind == "pagehide":
        with _pages_lock:
            page["closed"] = True
        log.warning(
            "page %s closing (pagehide, persisted=%s): %s",
            session,
            ev.get("persisted"),
            _fmt_state(state),
        )
        msg = "page closing"
    elif kind == "error":
        log.warning(
            "page %s error: %s at %s\n%s",
            session,
            _clip(ev.get("message"), 500),
            _clip(ev.get("source")),
            _clip(ev.get("stack"), 2000),
        )
        msg = "error: " + _clip(ev.get("message"), 200)
    elif kind == "game_start":
        log.info("page %s game started", session)
        msg = "game started"
    elif kind == "game_over":
        log.info("page %s game over: %s", session, _fmt_state(state))
        msg = f"game over (score {state.get('score') if state else '?'}, rows {state.get('rows') if state else '?'})"
    elif kind == "visibility":
        log.info("page %s visibility: %s", session, _fmt_state(state))
        msg = f"page {state.get('visibility') if state else '?'}"
    elif kind == "focus":
        log.debug("page %s focused=%s", session, ev.get("focused"))
        msg = "page focused" if ev.get("focused") else "page lost focus"
    else:
        log.warning("page %s sent an unknown event %r", session, kind)
        return
    publish({"type": "page", "event": kind, "message": msg, "t": ev.get("t")})


def watchdog() -> None:
    """Warn about pages that stopped sending heartbeats without closing."""
    while True:
        time.sleep(1)
        now = time.monotonic()
        with _pages_lock:
            gone = [
                (sid, now - p["last"], p.get("state"))
                for sid, p in _pages.items()
                if not p["closed"]
                and not p["silent"]
                and now - p["last"] > SILENT_AFTER
            ]
            for sid, _, _ in gone:
                _pages[sid]["silent"] = True
        for sid, ago, state in gone:
            hint = ""
            if state and state.get("visibility") == "hidden":
                hint = " It was last hidden, and Chrome slows timers in hidden tabs, so it may only be throttled."
            log.warning(
                "page %s went silent %.0fs ago without closing: the tab may have crashed or hung, "
                "or its window was closed. Last state: %s.%s",
                sid,
                ago,
                _fmt_state(state),
                hint,
            )
            publish(
                {
                    "type": "page",
                    "event": "silent",
                    "message": f"page silent for {ago:.0f}s",
                    "t": None,
                }
            )


class Handler(SimpleHTTPRequestHandler):
    def log_message(self, format, *args):
        log.debug("%s %s", self.address_string(), format % args)

    def log_error(self, format, *args):
        log.warning("%s %s", self.address_string(), format % args)

    def do_POST(self):
        if self.path != "/event":
            self.send_error(404)
            return
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            length = -1
        if not 0 < length <= MAX_BODY:
            log.warning(
                "rejected an event of %s bytes from %s",
                self.headers.get("Content-Length"),
                self.address_string(),
            )
            self.send_error(400)
            return
        raw = self.rfile.read(length)
        try:
            ev = json.loads(raw)
        except ValueError as e:
            log.warning("rejected a malformed event (%s): %r", e, raw[:200])
            self.send_error(400)
            return
        if not isinstance(ev, dict):
            log.warning("rejected an event that is not a JSON object: %r", raw[:200])
            self.send_error(400)
            return
        try:
            record(ev, self.address_string())
        except Exception:
            log.exception("failed to record event %r", raw[:200])
            self.send_error(500)
            return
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
        log.info("viewer connected from %s", self.address_string())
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
            log.info("viewer disconnected from %s", self.address_string())


class Server(ThreadingHTTPServer):
    daemon_threads = True

    def handle_error(self, request, client_address):
        log.exception("request from %s failed", client_address[0])


def main() -> None:
    p = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    p.add_argument("--port", type=int, default=5174)
    p.add_argument(
        "--log-level",
        default="INFO",
        help="DEBUG adds every key, heartbeat and request",
    )
    p.add_argument(
        "--log-file",
        help="also write the log to this file (keep it out of games/tetris)",
    )
    args = p.parse_args()

    handlers: list[logging.Handler] = [logging.StreamHandler()]
    if args.log_file:
        log_path = Path(args.log_file).resolve()
        if HERE in log_path.parents:
            p.error(
                "--log-file inside games/tetris would be served to the page; put it elsewhere"
            )
        handlers.append(logging.FileHandler(log_path))
    logging.basicConfig(
        level=args.log_level.upper(),
        format="%(asctime)s %(levelname)s %(message)s",
        handlers=handlers,
    )

    try:
        server = Server(("127.0.0.1", args.port), partial(Handler, directory=str(HERE)))
    except OSError:
        log.exception(
            "could not listen on 127.0.0.1:%d (is another server on that port?)",
            args.port,
        )
        raise SystemExit(1) from None
    threading.Thread(target=watchdog, name="watchdog", daemon=True).start()
    log.info(
        "Tetris at http://localhost:%d, keys at http://localhost:%d/keys.html",
        args.port,
        args.port,
    )
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        log.info("stopped")
    except Exception:
        log.exception("server crashed")
        raise


if __name__ == "__main__":
    main()
