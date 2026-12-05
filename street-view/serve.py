#!/usr/bin/env python3
"""Serve the Street View Drive page, with your Google Maps key put into it.

The key is GOOGLE_MAPS_API_KEY: from the environment, or else from the .env
at the top of the repository. Only the one page is served, never a file, and
to this computer only: the page carries the key.

    python3 street-view/serve.py            # http://127.0.0.1:5180
    python3 street-view/serve.py --port 5181
"""

import argparse
import logging
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

log = logging.getLogger("street-view")
HERE = Path(__file__).resolve().parent
KEY_NAME = "GOOGLE_MAPS_API_KEY"
PLACEHOLDER = "__GOOGLE_MAPS_API_KEY__"


def find_key() -> str:
    key = os.environ.get(KEY_NAME, "").strip()
    if key:
        return key
    for folder in HERE.parents:
        env_file = folder / ".env"
        if env_file.is_file():
            for line in env_file.read_text().splitlines():
                name, _, value = line.partition("=")
                if name.strip() == KEY_NAME:
                    return value.strip().strip("\"'")
            break
    return ""


class Handler(BaseHTTPRequestHandler):
    key = ""

    def do_GET(self) -> None:
        if urlsplit(self.path).path not in ("/", "/index.html"):
            self.send_error(404)
            return
        page = (HERE / "index.html").read_text().replace(PLACEHOLDER, self.key or PLACEHOLDER)
        body = page.encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format: str, *args) -> None:
        log.debug("%s %s", self.address_string(), format % args)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--port", type=int, default=5180)
    parser.add_argument("--host", default="127.0.0.1", help="keep it local: the page carries your key")
    args = parser.parse_args()
    logging.basicConfig(level=os.environ.get("LOG_LEVEL", "INFO").upper(), format="%(levelname)s %(message)s")

    Handler.key = find_key()
    if not Handler.key:
        log.warning("%s is not set: the page will say so. Set it and start again.", KEY_NAME)
    server = ThreadingHTTPServer((args.host, args.port), Handler)
    log.info("Street View Drive at http://%s:%d", args.host, args.port)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        log.info("Stopped.")


if __name__ == "__main__":
    main()
