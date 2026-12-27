"""Liopening: practice chess openings in your browser.

Run:  python3 app.py
It needs only Python 3.8 or newer. Nothing else to install.
"""
import json
import os
import sys
import threading
import webbrowser
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pgn

HERE = Path(__file__).resolve().parent
WEB = HERE / "web"
OPENINGS = HERE / "openings"
SAVE = HERE / "progress.json"
FIRST_PORT = 8765
TYPES = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8",
         ".woff2": "font/woff2", ".txt": "text/plain; charset=utf-8"}

LOCK = threading.Lock()  # one change to the save file at a time


def today():
    return datetime.now().strftime("%Y-%m-%d")


def load_progress():
    """A damaged file raises an error, so that we never write over it."""
    try:
        data = json.loads(SAVE.read_text(encoding="utf-8"))
    except FileNotFoundError:
        data = {"moves": {}, "today": {}}
    if not (isinstance(data, dict) and isinstance(data.get("moves"), dict) and isinstance(data.get("today"), dict)):
        raise ValueError(f"{SAVE.name} is damaged")
    if data["today"].get("date") != today():
        data["today"] = {"date": today(), "total": 0, "right": 0}
    return data


def store_progress(data):
    temp = SAVE.with_name(SAVE.name + ".tmp")
    temp.write_text(json.dumps(data, indent=1, sort_keys=True), encoding="utf-8")
    os.replace(temp, SAVE)  # the old file stays whole until the new one is ready


def save_answer(data, a):
    move_id, ok = a["id"], a["ok"]
    if not (isinstance(move_id, str) and 0 < len(move_id) <= 100 and isinstance(ok, bool)):
        raise ValueError("bad answer")
    old = data["moves"].get(move_id, {"streak": 0, "misses": 0})
    # A right answer adds to the streak, a miss sets it to 0.
    data["moves"][move_id] = {"streak": old["streak"] + 1 if ok else 0, "misses": old["misses"] + (not ok)}
    data["today"]["total"] += 1
    data["today"]["right"] += ok


def reset(data, a):
    if a.get("all") is True:
        data["moves"] = {}
        data["today"] = {"date": today(), "total": 0, "right": 0}
        return
    ids = a["ids"]
    if not (isinstance(ids, list) and all(isinstance(i, str) for i in ids)):
        raise ValueError("bad reset")
    for move_id in ids:
        data["moves"].pop(move_id, None)


CHANGES = {"/api/answer": save_answer, "/api/reset": reset}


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
                    return self.send(200, load_progress())
            except (OSError, ValueError) as e:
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
                data = load_progress()
                try:
                    change(data, body)
                except (ValueError, KeyError, TypeError):
                    return self.send(400, {"error": "bad request"})
                store_progress(data)
            self.send(200, data)
        except (OSError, ValueError) as e:
            print("Could not save:", e)
            self.send(500, {"error": "could not save"})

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
