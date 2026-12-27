"""Liopening: practice chess openings in your browser.

Run:  python3 app.py
It needs only Python 3.8 or newer. Nothing else to install.
"""
import json
import os
import sqlite3
import sys
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pgn
import store

HERE = Path(__file__).resolve().parent
WEB = HERE / "web"
OPENINGS = HERE / "openings"
FIRST_PORT = 8765
TYPES = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8",
         ".woff2": "font/woff2", ".txt": "text/plain; charset=utf-8"}

LOCK = threading.Lock()  # one use of the database at a time
CHANGES = {"/api/answer": store.save_answer, "/api/reset": store.reset}
STORE_ERRORS = (OSError, sqlite3.Error)


class Handler(BaseHTTPRequestHandler):
    def send(self, code, body, kind="application/json"):
        if not isinstance(body, bytes):
            body = json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def allowed(self):
        """Only this app's own page may talk to the server, not other websites."""
        port = self.server.server_address[1]
        hosts = (f"127.0.0.1:{port}", f"localhost:{port}")
        origin = self.headers.get("Origin")
        return self.headers.get("Host") in hosts and (origin is None or origin in ["http://" + h for h in hosts])

    def do_GET(self):
        if not self.allowed():
            return self.send(403, {"error": "not allowed"})
        path = self.path.split("?")[0]
        if path == "/api/openings":  # read each time, so a new PGN needs only a page reload
            return self.send(200, pgn.load(OPENINGS))
        if path == "/api/state":
            try:
                with LOCK:
                    return self.send(200, store.read())
            except STORE_ERRORS as e:
                print("Could not open your progress:", e)
                return self.send(500, {"error": "could not open progress"})
        file = WEB / (path.lstrip("/") or "index.html")
        if file.parent != WEB or not file.is_file() or file.suffix not in TYPES:
            return self.send(404, {"error": "not found"})
        self.send(200, file.read_bytes(), TYPES[file.suffix])

    def do_POST(self):
        if not self.allowed() or self.headers.get("Content-Type") != "application/json":
            return self.send(403, {"error": "not allowed"})
        change = CHANGES.get(self.path)
        if not change:
            return self.send(404, {"error": "not found"})
        try:
            size = int(self.headers.get("Content-Length", 0))
            if not 0 < size <= 1_000_000:
                raise ValueError("bad size")
            body = json.loads(self.rfile.read(size))
            if not isinstance(body, dict):
                raise ValueError("bad body")
        except ValueError:
            return self.send(400, {"error": "bad request"})
        try:
            with LOCK:
                data = store.write(change, body)
            self.send(200, data)
        except STORE_ERRORS as e:
            print("Could not save:", e)
            self.send(500, {"error": "could not save"})
        except (ValueError, KeyError, TypeError):
            self.send(400, {"error": "bad request"})

    def log_message(self, *args):
        pass


class Server(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = os.name != "nt"  # on Windows this would let two apps share a port


def main():
    for problem in pgn.load(OPENINGS)["problems"]:
        print("Check this PGN:", problem)
    for port in range(FIRST_PORT, FIRST_PORT + 20):
        try:
            server = Server(("127.0.0.1", port), Handler)
            break
        except OSError:
            continue
    else:
        sys.exit("No free port found. Close some programs and try again.")
    url = f"http://127.0.0.1:{port}/"
    print("Liopening is running:", url)
    print("Keep this window open while you practice.")
    print("To stop: press Ctrl+C, or close this window.")
    if "--no-browser" not in sys.argv:
        threading.Timer(0.5, webbrowser.open, [url]).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped. Your progress is saved.")


if __name__ == "__main__":
    main()
