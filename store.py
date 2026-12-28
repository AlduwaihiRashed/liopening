"""Saves your progress in practice.db, an SQLite database, and plans when each move comes back."""
import json
import os
import sqlite3
from contextlib import closing
from datetime import date, datetime, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
DB = HERE / "practice.db"
OLD_SAVE = HERE / "progress.json"  # used by an earlier version, imported once
WAITS = (1, 3, 7, 21)  # days until a move comes back, longer after each right answer

SCHEMA = (
    """CREATE TABLE IF NOT EXISTS moves (
         id     TEXT PRIMARY KEY,  -- position and right move
         streak INTEGER NOT NULL,  -- right answers in a row
         misses INTEGER NOT NULL,
         level  INTEGER NOT NULL,  -- how many waits it has earned
         seen   TEXT,              -- last answer, your local time
         due    TEXT               -- day it comes back; empty means now
       )""",
    """CREATE TABLE IF NOT EXISTS answers (
         n       INTEGER PRIMARY KEY,
         id      TEXT NOT NULL,
         correct INTEGER NOT NULL,  -- 1 = right, 0 = missed
         at      TEXT NOT NULL      -- your local time
       )""",
    "CREATE INDEX IF NOT EXISTS answers_at ON answers(at)",
    # Older JSON saves counted answers without recording individual moves.
    """CREATE TABLE IF NOT EXISTS legacy_totals (
         day TEXT PRIMARY KEY, total INTEGER NOT NULL, right INTEGER NOT NULL
       )""",
)


def stamp(when):
    return when.isoformat(sep=" ", timespec="seconds")


def schedule(level, due, ok, day):
    """The new (level, due day) after an answer on this day."""
    if not ok:
        return 0, day.isoformat()
    if due and due > day.isoformat():  # not due yet: extra practice does not move it further away
        return level, due
    level = min(level + 1, len(WAITS))
    return level, (day + timedelta(days=WAITS[level - 1])).isoformat()


def import_old(db):
    """Copy progress from the earlier versions. Where both have a move, progress.json is newer."""
    moves = {}  # id -> [streak, misses, seen]
    answers = []
    tables = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
    if "progress" in tables:
        for position, move, streak, misses, seen in db.execute(
                "SELECT position_id, move, streak, misses, updated_at FROM progress"):
            moves[f"{position}:{move}"] = [streak, misses, seen]
    if "attempts" in tables:
        answers += [(f"{p}:{m}", ok, at) for p, m, ok, at in
                    db.execute("SELECT position_id, move, correct, at FROM attempts ORDER BY id")]
    try:  # a damaged file stops the import, so that nothing in it gets lost
        try:
            data = json.loads(OLD_SAVE.read_text(encoding="utf-8"))
        except FileNotFoundError:
            data = {"moves": {}}
        daily = data.get("today", {})
        total, right = int(daily.get("total", 0)), int(daily.get("right", 0))
        for move_id, m in data["moves"].items():
            seen = stamp(datetime.fromtimestamp(m["seen"])) if "seen" in m else None
            seen = seen or moves.get(move_id, [0, 0, None])[2]
            moves[move_id] = [int(m["streak"]), int(m["misses"]), seen]
            for at, ok in m.get("history", []):
                when = stamp(datetime.fromtimestamp(at))
                answers.append((move_id, int(ok), when))
                if when[:10] == daily.get("date"):
                    total -= 1
                    right -= int(ok)
        if total > 0 and 0 <= right <= total:
            db.execute("INSERT INTO legacy_totals VALUES (?,?,?)", (daily["date"], total, right))
    except (AttributeError, KeyError, TypeError, ValueError, OverflowError) as e:
        raise sqlite3.DatabaseError(f"{OLD_SAVE.name} is damaged") from e

    for move_id, (streak, misses, seen) in moves.items():
        level, due = 0, None  # without a date, the move is due now
        if seen:
            level, due = schedule(0, None, streak > 0, date.fromisoformat(seen[:10]))
        db.execute("INSERT OR REPLACE INTO moves VALUES (?,?,?,?,?,?)", (move_id, streak, misses, level, seen, due))
    db.executemany("INSERT INTO answers (id, correct, at) VALUES (?,?,?)", answers)
    # Everything is copied, so the first version's tables can go.
    db.execute("DROP TABLE IF EXISTS progress")
    db.execute("DROP TABLE IF EXISTS attempts")


def connect():
    db = sqlite3.connect(DB, timeout=10, isolation_level=None)  # we start transactions ourselves
    try:
        version = lambda: db.execute("PRAGMA user_version").fetchone()[0]
        if version() < 2:
            with db:  # all of the import, or none of it
                db.execute("BEGIN IMMEDIATE")
                old_version = version()  # a second copy may have upgraded while we waited
                if old_version < 2:
                    for statement in SCHEMA:
                        db.execute(statement)
                    if old_version == 0:
                        import_old(db)
                    db.execute("PRAGMA user_version = 2")
            if old_version == 0 and OLD_SAVE.exists():
                os.replace(OLD_SAVE, OLD_SAVE.with_name(OLD_SAVE.name + ".old"))
    except BaseException:
        db.close()
        raise
    return db


def state(db):
    moves = {r[0]: {"streak": r[1], "misses": r[2], "seen": r[3], "due": r[4]}
             for r in db.execute("SELECT id, streak, misses, seen, due FROM moves")}
    day = date.today().isoformat()
    total, right = db.execute("SELECT COUNT(*), COALESCE(SUM(correct), 0) FROM answers WHERE at >= ?",
                              (day,)).fetchone()
    old_total, old_right = db.execute("SELECT total, right FROM legacy_totals WHERE day = ?",
                                      (day,)).fetchone() or (0, 0)
    return {"moves": moves, "today": {"date": day, "total": total + old_total, "right": right + old_right}}


def save_answer(db, a):
    move_id, ok = a["id"], a["ok"]
    if not (isinstance(move_id, str) and 0 < len(move_id) <= 100 and isinstance(ok, bool)):
        raise ValueError("bad answer")
    now = datetime.now()
    streak, misses, level, due = db.execute(
        "SELECT streak, misses, level, due FROM moves WHERE id = ?", (move_id,)).fetchone() or (0, 0, 0, None)
    level, due = schedule(level, due, ok, now.date())
    # A right answer adds to the streak, a miss sets it to 0.
    db.execute("INSERT OR REPLACE INTO moves VALUES (?,?,?,?,?,?)",
               (move_id, streak + 1 if ok else 0, misses + (not ok), level, stamp(now), due))
    db.execute("INSERT INTO answers (id, correct, at) VALUES (?,?,?)", (move_id, int(ok), stamp(now)))


def reset(db, a):
    if a.get("all") is True:
        db.execute("DELETE FROM moves")
        db.execute("DELETE FROM answers")
        db.execute("DELETE FROM legacy_totals")
        return
    ids = a["ids"]
    if not (isinstance(ids, list) and all(isinstance(i, str) for i in ids)):
        raise ValueError("bad reset")
    db.executemany("DELETE FROM moves WHERE id = ?", [(i,) for i in ids])  # the answers stay in the history


def read():
    with closing(connect()) as db:
        return state(db)


def write(change, body):
    """Apply one change and return the new state."""
    with closing(connect()) as db:
        with db:  # all of it, or nothing
            db.execute("BEGIN IMMEDIATE")
            change(db, body)
        return state(db)
