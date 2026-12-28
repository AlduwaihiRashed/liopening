"""Asks Stockfish whether a move is good. Stockfish is optional.

It is found through the LIOPENING_STOCKFISH variable, or else on PATH.
The page checks the rules of chess. Here the text sent to the engine is only checked
for its shape, so that no other command can reach the engine.
"""
import math
import os
import queue
import re
import shutil
import subprocess
import threading
import time

MOVE_TIME = 400  # milliseconds for each of the two searches
TIMEOUT = 5  # seconds to wait for an answer before the engine is restarted
REPLY_MOVES = 6  # how much of the engine's line is returned
LIMITS = ((0.3, "blunder"), (0.2, "mistake"), (0.1, "inaccuracy"))

MOVE = re.compile(r"[a-h][1-8][a-h][1-8][qrbn]?")
RANK = re.compile(r"[pnbrqkPNBRQK1-8]{1,8}")
FIELDS = (re.compile(r"[wb]"), re.compile(r"-|(?!.*(.).*\1)[KQkq]{1,4}"), re.compile(r"-|[a-h][36]"),
          re.compile(r"\d{1,4}"), re.compile(r"[1-9]\d{0,3}"))
SCORE = re.compile(r" score (cp|mate) (-?\d+)")


class EngineError(Exception):
    """There is no engine, or it stopped working."""


def find():
    """The command that starts the engine, or None."""
    wanted = os.environ.get("LIOPENING_STOCKFISH")
    path = shutil.which(wanted or "stockfish")
    return [path] if path else None


def check_fen(fen):
    parts = fen.split(" ") if isinstance(fen, str) else []
    if len(parts) != 6 or not all(f.fullmatch(p) for f, p in zip(FIELDS, parts[1:])):
        raise ValueError("bad position")
    ranks = parts[0].split("/")
    if (len(ranks) != 8 or not all(RANK.fullmatch(r) for r in ranks)
            or any(sum(int(c) if c.isdigit() else 1 for c in r) != 8 for r in ranks)
            or parts[0].count("K") != 1 or parts[0].count("k") != 1
            or set("pP") & set(ranks[0] + ranks[7])):
        raise ValueError("bad position")


def chances(kind, value):
    """Winning chances from -1 to 1, for the side that moves."""
    if kind == "mate":
        return 1.0 if value > 0 else -1.0
    return 2 / (1 + math.exp(max(-100.0, min(100.0, -0.00368208 * value)))) - 1


def verdict(drop):
    return next((name for limit, name in LIMITS if drop >= limit), "ok")


class Engine:
    def __init__(self, command=None, move_time=MOVE_TIME, timeout=TIMEOUT):
        self.command, self.move_time, self.timeout = command or find(), move_time, timeout
        self.process = self.output = None
        self.lock = threading.Lock()  # one search at a time

    def available(self):
        """True if the engine starts and answers."""
        with self.lock:
            try:
                self.start()
                return True
            except EngineError:
                self.stop()
                return False

    def judge(self, fen, move):
        """{verdict, line}: how bad the move is, and the engine's reply line in UCI."""
        check_fen(fen)
        if not isinstance(move, str) or not MOVE.fullmatch(move):
            raise ValueError("bad move")
        with self.lock:
            for attempt in (1, 2):  # a dead engine is restarted once
                try:
                    self.start()
                    return self.compare(fen, move)
                except EngineError:
                    self.stop()
                    if attempt == 2:
                        raise

    def compare(self, fen, move):
        best, _ = self.search(fen)
        score, line = self.search(fen, move)
        # For an illegal move the engine searches the legal ones instead.
        if not line or line[0] != move:
            raise ValueError("illegal move")
        return {"verdict": verdict(best - score), "line": line[1:1 + REPLY_MOVES]}

    def search(self, fen, move=None):
        """(winning chances, best line) for a position, or for one move in it."""
        self.send(f"position fen {fen}")
        self.send(f"go movetime {self.move_time}" + (f" searchmoves {move}" if move else ""))
        found = None
        rows = self.read_until("bestmove")
        for row in rows:
            score = SCORE.search(row)
            if score and " pv " in row and "bound" not in row:
                found = chances(score[1], int(score[2])), row.split(" pv ")[1].split()
        if rows[-1].split()[1:2] == ["(none)"]:
            raise ValueError("no move to search")  # the game is already over
        if not found:
            raise EngineError("the engine gave no score")
        return found

    def start(self):
        if self.process and self.process.poll() is None:
            return
        self.stop()
        if not self.command:
            raise EngineError("no engine")
        try:
            self.process = subprocess.Popen(
                self.command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL, universal_newlines=True,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        except OSError as e:
            raise EngineError(str(e))
        self.output = queue.Queue()  # read on a thread, so that waiting can time out
        threading.Thread(target=self.read, args=(self.process.stdout, self.output), daemon=True).start()
        self.send("uci")
        self.read_until("uciok")

    def stop(self):
        process, self.process = self.process, None
        if process:
            process.kill()
            process.wait()
            try:
                process.stdin.close()
            except OSError:
                pass

    @staticmethod
    def read(stream, output):
        with stream:
            for row in stream:
                output.put(row.strip())
        output.put(None)  # the engine closed

    def send(self, command):
        try:
            self.process.stdin.write(command + "\n")
            self.process.stdin.flush()
        except OSError as e:
            raise EngineError(str(e))

    def read_until(self, word):
        rows, end = [], time.monotonic() + self.timeout
        while True:
            try:
                row = self.output.get(timeout=max(0, end - time.monotonic()))
            except queue.Empty:
                raise EngineError("the engine does not answer")
            if row is None:
                raise EngineError("the engine stopped")
            rows.append(row)
            if row.split(" ")[0] == word:
                return rows
