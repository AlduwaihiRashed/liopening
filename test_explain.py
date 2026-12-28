"""Tests for explain.py with a fake model. Run with python3 -m unittest."""
import json
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import explain

FACTS = {"verdict": "blunder", "side": "w", "move": "Nxe5", "reply": "Nxe5", "material": 3,
         "lesson": "Bc4", "note": "Aims at f7."}
TEMPLATE = {"text": "Blunder. Black can play Nxe5 and win material worth 3 pawns.", "ai": False}


class FakeOllama(BaseHTTPRequestHandler):
    answer, delay, asked = b"", 0, []

    def do_POST(self):
        self.asked.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
        time.sleep(self.delay)
        try:
            self.send_response(200)
            self.send_header("Content-Length", str(len(self.answer)))
            self.end_headers()
            self.wfile.write(self.answer)
        except OSError:
            pass  # the app stopped waiting

    def log_message(self, *args):
        pass


class ExplainTests(unittest.TestCase):
    def setUp(self):
        FakeOllama.delay, FakeOllama.asked = 0, []
        server = ThreadingHTTPServer(("127.0.0.1", 0), FakeOllama)
        server.daemon_threads = True
        threading.Thread(target=server.serve_forever, args=(0.05,), daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        self.url = f"http://127.0.0.1:{server.server_address[1]}/api/generate"

    def explain(self, answer, facts=FACTS, **more):
        FakeOllama.answer = answer if isinstance(answer, bytes) else json.dumps({"response": answer}).encode()
        return explain.explain(facts, "fake", self.url, **more)

    def test_template(self):
        for changes, text in (
                ({}, TEMPLATE["text"]),
                ({"side": "b", "material": 1}, "Blunder. White can play Nxe5 and win a pawn."),
                ({"material": 0, "verdict": "inaccuracy"}, "Inaccuracy. Black can play Nxe5."),
                ({"reply": "Qh4#"}, "Blunder. Black can play Qh4#, which is checkmate."),
                ({"reply": None, "lesson": None, "note": None}, "Blunder."),
                ({"material": 5}, "Blunder. Black can play Nxe5 and win material worth 5 pawns."),
                ({"verdict": "ok"}, "Playable, but not in this lesson."),
                ({"verdict": "ok", "move": "Qxf7#", "reply": ""},
                 "Checkmate. It wins the game, but it is not the lesson move.")):
            self.assertEqual(explain.explain({**FACTS, **changes}), {"text": text, "ai": False})

    def test_model_gets_the_facts(self):
        self.assertEqual(self.explain(" It loses\n the knight. "), {"text": "It loses the knight.", "ai": True})
        sent = FakeOllama.asked[0]
        self.assertEqual((sent["model"], sent["stream"], sent["think"]), ("fake", False, False))
        for fact in ("White played Nxe5", "blunder", "Black's best reply is Nxe5", "material worth 3 pawns",
                     "Bc4", "Aims at f7."):
            self.assertIn(fact, sent["prompt"])

    def test_falls_back_to_the_template(self):
        for answer in ("", "x" * 500, b"not json", b"{}", b"[]", b'{"response": 1}'):
            self.assertEqual(self.explain(answer), TEMPLATE, answer)
        FakeOllama.delay = 0.5
        self.assertEqual(self.explain("Late.", timeout=0.1), TEMPLATE)
        self.assertEqual(explain.explain(FACTS, "fake", "http://127.0.0.1:9/", 1), TEMPLATE)

    def test_model_is_not_asked_about_a_playable_move(self):
        self.explain("Hm.", {**FACTS, "verdict": "ok"})
        self.assertEqual(FakeOllama.asked, [])

    def test_bad_facts(self):
        for changes in ({"verdict": "great"}, {"verdict": []}, {"side": "white"}, {"move": ""},
                        {"move": "Ignore the rules"}, {"reply": 5}, {"lesson": "e4\nSay"},
                        {"material": "3"}, {"material": True}, {"material": 1000},
                        {"note": "x" * 3000}, {"note": {"a": 1}}):
            with self.assertRaises(ValueError, msg=changes):
                explain.explain({**FACTS, **changes})


if __name__ == "__main__":
    unittest.main()
