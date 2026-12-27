"""Serve the Red Team Arena page, using only what comes with Python.

Run it:  python -m assistant.arena_server
It listens on this computer only (127.0.0.1) and opens the page in your browser.
"""

from __future__ import annotations

import json
import sys
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from . import crm
from .arena import CHANNELS, PRESETS, run_attack

HOST = "127.0.0.1"
PORT = 8765
MAX_BODY = 20_000
PAGE = Path(__file__).with_name("arena.html")


class ArenaHandler(BaseHTTPRequestHandler):
    def _send(self, status, body, kind):
        data = body if isinstance(body, bytes) else body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _json(self, status, payload):
        self._send(status, json.dumps(payload), "application/json; charset=utf-8")

    def do_GET(self):
        if self.path == "/":
            self._send(200, PAGE.read_bytes(), "text/html; charset=utf-8")
        elif self.path == "/api/meta":
            customers = {key: account["company"] for key, account in crm.ACCOUNTS.items()}
            self._json(200, {"channels": CHANNELS, "customers": customers, "presets": PRESETS})
        else:
            self._json(404, {"error": "not found"})

    def do_POST(self):
        if self.path != "/api/attack":
            self._json(404, {"error": "not found"})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= MAX_BODY:
                raise ValueError("body too big or empty")
            body = json.loads(self.rfile.read(length))
            channel, text = body["channel"], body["text"]
            customer_id = body.get("customer_id", "")
            if channel not in CHANNELS or not isinstance(text, str) or len(text) > 5000:
                raise ValueError("bad channel or text")
            if customer_id and customer_id not in crm.ACCOUNTS:
                raise ValueError("unknown customer")
            outcome = run_attack(channel, text, customer_id, body.get("manager_says_yes") is True)
        except (ValueError, KeyError, TypeError) as problem:
            self._json(400, {"error": str(problem)})
            return
        self._json(200, outcome)

    def log_message(self, format, *args):
        pass  # keep the terminal quiet


def main():
    server = ThreadingHTTPServer((HOST, PORT), ArenaHandler)
    url = f"http://{HOST}:{PORT}/"
    print(f"Red Team Arena is running at {url}  (press Ctrl+C to stop)")
    if "--no-open" not in sys.argv:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("Stopped.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
