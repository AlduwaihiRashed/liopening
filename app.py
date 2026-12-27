"""Opening practice: a small local web app that saves to SQLite.

Run:  python3 app.py
It needs only Python 3.8 or newer. Nothing else to install.
"""
import json
import os
import sqlite3
import sys
import threading
import webbrowser
from contextlib import closing
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
WEB = HERE / "web"
DB = HERE / "practice.db"
FIRST_PORT = 8765
TYPES = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8",
         ".woff2": "font/woff2", ".txt": "text/plain; charset=utf-8"}

SCHEMA = """
CREATE TABLE IF NOT EXISTS progress (
  position_id TEXT PRIMARY KEY,
  fen         TEXT NOT NULL,
  move        TEXT NOT NULL,          -- the right move
  streak      INTEGER NOT NULL,       -- right answers in a row
  misses      INTEGER NOT NULL,
  updated_at  TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS attempts (
  id          INTEGER PRIMARY KEY,
  position_id TEXT NOT NULL,
  fen         TEXT NOT NULL,
  move        TEXT NOT NULL,
  correct     INTEGER NOT NULL,       -- 1 = right, 0 = missed
  at          TEXT NOT NULL           -- your local time
);
CREATE INDEX IF NOT EXISTS attempts_at ON attempts(at);
"""


def connect():
    return sqlite3.connect(DB, timeout=10)


def state(db):
    rows = db.execute("SELECT position_id, streak, misses FROM progress")
    progress = {r[0]: {"s": r[1], "m": r[2]} for r in rows}
    today = datetime.now().strftime("%Y-%m-%d")
    total, right = db.execute(
        "SELECT COUNT(*), COALESCE(SUM(correct), 0) FROM attempts WHERE at >= ?", (today,)).fetchone()
    return {"progress": progress, "today": {"total": total, "right": right}}


def save_answer(db, a):
    pid, fen, move, ok = a["id"], a["fen"], a["move"], a["ok"]
    if not (all(isinstance(x, str) and 0 < len(x) <= 100 for x in (pid, fen, move)) and isinstance(ok, bool)):
        raise ValueError("bad answer")
    now = datetime.now().isoformat(sep=" ", timespec="seconds")
    with db:  # both tables change together, or not at all
        db.execute("INSERT INTO attempts (position_id, fen, move, correct, at) VALUES (?,?,?,?,?)",
                   (pid, fen, move, int(ok), now))
        # Same row again: a right answer adds to the streak, a miss sets it to 0.
        db.execute("""INSERT INTO progress (position_id, fen, move, streak, misses, updated_at)
                      VALUES (?,?,?,?,?,?)
                      ON CONFLICT(position_id) DO UPDATE SET
                        streak = CASE WHEN excluded.streak = 1 THEN streak + 1 ELSE 0 END,
                        misses = misses + excluded.misses,
                        move = excluded.move, updated_at = excluded.updated_at""",
                   (pid, fen, move, int(ok), int(not ok), now))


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
        if path == "/api/state":
            with closing(connect()) as db:
                return self.send(200, state(db))
        file = WEB / (path.lstrip("/") or "index.html")
        if file.parent != WEB or not file.is_file() or file.suffix not in TYPES:
            return self.send(404, {"error": "not found"})
        self.send(200, file.read_bytes(), TYPES[file.suffix])

    def do_POST(self):
        if not self.allowed() or self.headers.get("Content-Type") != "application/json":
            return self.send(403, {"error": "not allowed"})
        if self.path != "/api/answer":
            return self.send(404, {"error": "not found"})
        try:
            size = int(self.headers.get("Content-Length", 0))
            if not 0 < size <= 5000:
                raise ValueError("bad size")
            answer = json.loads(self.rfile.read(size))
            with closing(connect()) as db:
                save_answer(db, answer)
                self.send(200, state(db))
        except (ValueError, KeyError, TypeError):
            self.send(400, {"error": "bad answer"})
        except sqlite3.Error as e:
            print("Could not save:", e)
            self.send(500, {"error": "could not save"})

    def log_message(self, *args):
        pass


class Server(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = os.name != "nt"  # on Windows this would let two apps share a port


def main():
    with closing(connect()) as db:
        db.executescript(SCHEMA)
    for port in range(FIRST_PORT, FIRST_PORT + 20):
        try:
            server = Server(("127.0.0.1", port), Handler)
            break
        except OSError:
            continue
    else:
        sys.exit("No free port found. Close some programs and try again.")
    url = f"http://127.0.0.1:{port}/"
    print("Opening practice is running:", url)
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
