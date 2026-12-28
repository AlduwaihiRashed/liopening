"""Tests for pgn.py. Run with python3 -m unittest."""
import tempfile
import unittest
from pathlib import Path

import pgn


def read(movetext, color="w"):
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "a.pgn"
        path.write_text('[Event "Test"]\n\n' + movetext, encoding="utf-8")
        lines, warnings, problems, _ = pgn.read_file(path, color)
    assert not problems, problems
    return lines, warnings


class PgnTests(unittest.TestCase):
    def test_each_move_keeps_its_comment(self):
        (line,), _ = read("{Intro} 1. e4 {Takes space. [%cal Gd1h5]} e5 2. Nf3 {Attacks e5.} {Develops.} *")
        self.assertEqual(line["comments"], ["Takes space.", "", "Attacks e5. Develops."])
        self.assertEqual(line["note"], "Attacks e5. Develops.")

    def test_comment_at_the_start_of_a_variation(self):
        lines, _ = read("1. e4 e5 ({The Sicilian.} 1... c5 {Fights for d4.}) 2. Nf3 *")
        self.assertEqual(lines[0]["comments"], ["", "", ""])
        self.assertEqual(lines[1]["moves"], ["e4", "c5"])
        self.assertEqual(lines[1]["comments"], ["", "The Sicilian. Fights for d4."])

    def test_comment_after_a_variation_stays_with_the_main_move(self):
        lines, _ = read("1. e4 e5 (1... c5) {Symmetry.} 2. Nf3 *")
        self.assertEqual(lines[0]["comments"], ["", "Symmetry.", ""])

    def test_your_marked_variation_is_a_warning(self):
        text = ("1. e4 e5 2. Nf3 Nc6 3. Bc4 (3. Nxe5?? {Gives a knight.} 3... Nxe5 {Wins it.}) "
                "3... Bc5 *")
        lines, warnings = read(text)
        self.assertEqual([x["name"] for x in lines], ["Test"])
        self.assertEqual(lines[0]["moves"], ["e4", "e5", "Nf3", "Nc6", "Bc4", "Bc5"])
        self.assertEqual(warnings, [{"after": ["e4", "e5", "Nf3", "Nc6"], "moves": ["Nxe5", "Nxe5"],
                                     "mark": "??", "comments": ["Gives a knight.", "Wins it."]}])

    def test_number_marks(self):
        for nag, mark in (("$2", "?"), ("$4", "??"), ("$6", "?!")):
            _, (warning,) = read(f"1. e4 (1. f3 {nag}) 1... e5 *")
            self.assertEqual((warning["moves"], warning["mark"]), (["f3"], mark))

    def test_number_marks_touching_the_move(self):
        for gap in ("", " "):
            for nag, mark in (("$2", "?"), ("$4", "??"), ("$6", "?!")):
                lines, (warning,) = read(f"1. e4 (1. f3{gap}{nag} {{Bad}}) e5 2. Nf3 *")
                self.assertEqual((warning["moves"], warning["mark"], warning["comments"]), (["f3"], mark, ["Bad"]))
                self.assertEqual([x["moves"] for x in lines], [["e4", "e5", "Nf3"]])

    def test_different_comments_on_one_move_are_reported(self):
        for text, count in (("1. e4 {A} (1. e4 {B}) e5 2. Nf3 *", 1), ("1. e4 {A} (1. e4 {A}) e5 2. Nf3 *", 0),
                            ("1. e4 {A} (1. e4) e5 2. Nf3 *", 0)):
            lines, warnings, conflicts = pgn.variations(text, "w")
            self.assertEqual((len(lines), len(conflicts)), (1, count), text)

    def test_opponent_mistakes_and_good_marks_stay_lines(self):
        for text in ("1. e4 e5 (1... f6?) *", "1. e4 (1. d4!?) e5 *", "1. e4 (1. d4 $1) *"):
            lines, warnings = read(text)
            self.assertEqual((len(lines), warnings), (2, []), text)

    def test_marked_main_move_stays_in_its_line(self):
        lines, warnings = read("1. f4?! e5 2. g4?? Qh4# *")
        self.assertEqual(lines[0]["moves"], ["f4", "e5", "g4", "Qh4#"])
        self.assertEqual(warnings, [])

    def test_warning_does_not_join_the_same_lesson_move(self):
        lines, warnings = read("1. e4 (1. e4?) e5 *")
        self.assertEqual(lines[0]["moves"], ["e4", "e5"])
        self.assertEqual(warnings[0]["moves"], ["e4"])

    def test_repeated_variations_are_one_line(self):
        lines, _ = read("1. e4 e5 (1... e5 2. Nf3) *")
        self.assertEqual([(x["name"], x["moves"]) for x in lines], [("Test", ["e4", "e5", "Nf3"])])

    def test_line_names(self):
        lines, _ = read("1. e4 e5 (1... c5) (1... e6) *")
        self.assertEqual([x["name"] for x in lines], ["Test (1)", "Test (2)", "Test (3)"])


if __name__ == "__main__":
    unittest.main()
