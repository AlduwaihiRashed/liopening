"""Run with python3 -m unittest. All saves go to a temporary folder."""
import json
import sqlite3
import tempfile
import unittest
from contextlib import closing
from datetime import date, datetime, timedelta
from pathlib import Path
from unittest.mock import patch

import store


class PracticeTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        root = Path(folder.name)
        files = patch.multiple(store, DB=root / "practice.db", OLD_SAVE=root / "progress.json")
        files.start()
        self.addCleanup(files.stop)

    def test_intervals_and_miss(self):
        day = date(2026, 12, 31)
        level, due = 0, None
        for days in (1, 3, 7, 21, 21):
            level, due = store.schedule(level, due, True, day)
            self.assertEqual(store.schedule(level, due, True, day), (level, due))
            day += timedelta(days=days)
            self.assertEqual(due, day.isoformat())
        level, due = store.schedule(level, due, False, day)
        self.assertEqual((level, due), (0, day.isoformat()))
        self.assertEqual(store.schedule(level, due, True, day), (1, (day + timedelta(days=1)).isoformat()))

    def test_json_without_dates_keeps_streaks_and_daily_totals(self):
        day = date.today().isoformat()
        store.OLD_SAVE.write_text(json.dumps({
            "moves": {"w1:Nf3": {"streak": 3, "misses": 2}},
            "today": {"date": day, "total": 5, "right": 4}
        }))
        state = store.read()
        self.assertEqual(state["moves"]["w1:Nf3"], dict(streak=3, misses=2, seen=None, due=None))
        self.assertEqual(state["today"], dict(date=day, total=5, right=4))
        self.assertTrue(store.OLD_SAVE.with_suffix(".json.old").exists())
        saved = store.write(store.save_answer, {"id": "w1:Nf3", "ok": True})
        self.assertEqual(saved["moves"]["w1:Nf3"]["streak"], 4)
        self.assertGreater(saved["moves"]["w1:Nf3"]["due"], day)
        self.assertEqual(saved["today"], dict(date=day, total=6, right=5))
        self.assertEqual(store.read(), saved)
        self.assertEqual(store.write(store.reset, {"all": True})["today"]["total"], 0)

    def test_json_history_counted_once(self):
        now = datetime.now()
        store.OLD_SAVE.write_text(json.dumps({
            "moves": {"b1:e5": {"streak": 0, "misses": 1, "seen": now.timestamp(),
                                "history": [[now.timestamp(), False]]}},
            "today": {"date": now.date().isoformat(), "total": 1, "right": 0}
        }))
        state = store.read()
        self.assertEqual(state["moves"]["b1:e5"]["due"], now.date().isoformat())
        self.assertEqual(store.read()["today"]["total"], 1)

    def test_original_sqlite_progress_and_attempts(self):
        with closing(sqlite3.connect(store.DB)) as db:
            db.executescript("""
                CREATE TABLE progress(position_id, move, streak, misses, updated_at);
                INSERT INTO progress VALUES ('b1','e5',2,3,'2025-01-01 12:00:00');
                CREATE TABLE attempts(id, position_id, move, correct, at);
                INSERT INTO attempts VALUES (1,'b1','e5',1,'2025-01-01 12:00:00');
            """)
        move = store.read()["moves"]["b1:e5"]
        self.assertEqual(move, dict(streak=2, misses=3, seen="2025-01-01 12:00:00", due="2025-01-02"))
        with closing(store.connect()) as db:
            self.assertEqual(db.execute("SELECT id, correct FROM answers").fetchall(), [("b1:e5", 1)])

    def test_existing_schedule_and_history_survive_upgrade(self):
        with closing(sqlite3.connect(store.DB)) as db:
            db.executescript("""
                CREATE TABLE moves(id PRIMARY KEY, streak, misses, level, seen, due);
                INSERT INTO moves VALUES ('w1:Nf3',6,2,4,'2026-01-01 12:00:00','2026-01-22');
                CREATE TABLE answers(n INTEGER PRIMARY KEY, id, correct, at);
                INSERT INTO answers VALUES (1,'w1:Nf3',1,'2026-01-01 12:00:00');
                PRAGMA user_version = 1;
            """)
        with closing(store.connect()) as db:
            self.assertEqual(db.execute("SELECT * FROM moves").fetchall(),
                             [("w1:Nf3", 6, 2, 4, "2026-01-01 12:00:00", "2026-01-22")])
            self.assertEqual(db.execute("SELECT * FROM answers").fetchall(),
                             [(1, "w1:Nf3", 1, "2026-01-01 12:00:00")])
