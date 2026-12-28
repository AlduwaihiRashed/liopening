"""Tests for engine.py with a fake engine. Run with python3 -m unittest."""
import json
import os
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path
from unittest.mock import patch

import app
import engine

START = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"

# The best move is worth BEST. A searched move gets the score in SCORES.
# "a2a3" makes the engine exit, "h2h3" makes it silent, "e2e3" gives no score.
# A position with no pawns counts as a finished game.
FAKE = r'''
import sys, time
BEST = "cp 50"
SCORES = {"e2e4": "cp 40", "b2b3": "cp 0", "c2c3": "cp -40", "g2g4": "cp -200",
          "f2f3": "mate -3", "d2d4": "mate 2"}
over = False
for row in sys.stdin:
    words = row.split()
    if words[0] == "uci":
        print("uciok", flush=True)
    elif words[0] == "position":
        over = "p" not in words[2]
    elif words[0] == "go":
        move = words[-1] if "searchmoves" in words else None
        if move == "a2a3":
            sys.exit()
        if move == "h2h3":
            time.sleep(60)
        if over:
            print("info depth 0 score mate 0")
            print("bestmove (none)", flush=True)
            continue
        if move == "e2e3":
            print("bestmove e2e4", flush=True)
            continue
        if move not in SCORES:
            move, score = "e2e4", BEST  # as a real engine does for an illegal move
        else:
            score = SCORES[move]
        print(f"info depth 9 multipv 1 score {score} nodes 1 pv {move} e7e5 g1f3")
        print("info depth 10 multipv 1 score cp 900 lowerbound nodes 2 pv e2e4")
        print(f"bestmove {move}", flush=True)
'''


class EngineTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        fake = Path(folder.name) / "fake.py"
        fake.write_text(FAKE)
        self.engine = engine.Engine([sys.executable, str(fake)], move_time=1, timeout=2)
        self.addCleanup(self.engine.stop)

    def test_verdicts_and_reply(self):
        for move, expected in (("e2e4", "ok"), ("b2b3", "ok"), ("c2c3", "inaccuracy"),
                               ("g2g4", "blunder")):
            self.assertEqual(self.engine.judge(START, move),
                             {"verdict": expected, "line": ["e7e5", "g1f3"]}, move)
        self.assertEqual([engine.verdict(d) for d in (0.09, 0.1, 0.2, 0.3)],
                         ["ok", "inaccuracy", "mistake", "blunder"])

    def test_mate_scores(self):
        self.assertEqual(self.engine.judge(START, "f2f3")["verdict"], "blunder")
        self.assertEqual(self.engine.judge(START, "d2d4")["verdict"], "ok")
        self.assertEqual((engine.chances("mate", 5), engine.chances("mate", -1)), (1, -1))
        self.assertEqual((engine.chances("cp", 10 ** 9), engine.chances("cp", -10 ** 9)), (1, -1))

    def test_bad_input_never_reaches_the_engine(self):
        for fen, move in ((START + "\nquit", "e2e4"), (START, "e2e4\nquit"), (START, "e2e4 d2d4"),
                          (START, None), (None, "e2e4"), ("startpos", "e2e4"),
                          (START.replace("KQkq", "KKKK"), "e2e4"), (START.replace("KQkq", "KQkK"), "e2e4"),
                          (START[:-1] + "0", "e2e4"),
                          (START.replace(" w ", "\nw "), "e2e4"), (START.replace("K", "Q"), "e2e4"),
                          (START.replace("8/8", "9/8", 1), "e2e4")):
            with self.assertRaises(ValueError, msg=repr((fen, move))):
                self.engine.judge(fen, move)
        self.assertIsNone(self.engine.process)

    def test_illegal_move(self):
        with self.assertRaises(ValueError):
            self.engine.judge(START, "e2e5")

    def test_restarts_after_it_dies(self):
        for move in ("a2a3", "h2h3"):
            self.engine.timeout = 0.5
            with self.assertRaises(engine.EngineError):
                self.engine.judge(START, move)
            self.engine.timeout = 2
            self.assertEqual(self.engine.judge(START, "e2e4")["verdict"], "ok")
        self.engine.process.kill()
        self.engine.process.wait()
        self.assertEqual(self.engine.judge(START, "e2e4")["verdict"], "ok")

    def test_http_status_tells_a_broken_engine_from_bad_input(self):
        server = app.Server(("127.0.0.1", 0), app.Handler)
        threading.Thread(target=server.serve_forever, args=(0.05,), daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        url = f"http://127.0.0.1:{server.server_address[1]}/api/judge"
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))

        def status(body):
            request = urllib.request.Request(url, body.encode(), {"Content-Type": "application/json"})
            try:
                with opener.open(request, timeout=10) as reply:
                    return reply.status
            except urllib.error.HTTPError as e:
                with e:
                    return e.code

        with patch.object(app, "ENGINE", self.engine):
            for fen, move, expected in ((START, "e2e4", 200), (START, "e2e3", 503), (START, "e2e5", 400),
                                        ("8/8/8/8/8/8/8/K6k w - - 0 1", "a1a2", 400)):
                self.assertEqual(status(json.dumps({"fen": fen, "move": move})), expected, move)
            self.assertEqual(status("not json"), 400)

    def test_missing_engine(self):
        with patch.dict(os.environ, LIOPENING_STOCKFISH=os.path.join("no", "such", "engine")):
            missing = engine.Engine()
        self.assertFalse(missing.available())
        with self.assertRaises(engine.EngineError):
            missing.judge(START, "e2e4")
        self.assertTrue(self.engine.available())


if __name__ == "__main__":
    unittest.main()
