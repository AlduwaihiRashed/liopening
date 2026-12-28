"""Reads the PGN files in openings/ and turns them into lines of play.

It only reads the text of the files. The page checks that the moves are legal.
Every variation becomes its own line, except a move of yours marked ?, ?? or ?!,
which is returned as a warning.
"""
import re
from pathlib import Path

COLORS = (("white", "w", "White"), ("black", "b", "Black"))

HEADER = re.compile(r'\s*\[\s*(\w+)\s+"((?:\\.|[^"\\])*)"\s*\]')
TOKEN = re.compile(r"""
      \{(?P<comment>[^}]*)\}          # {a comment}
    | ;[^\n]*                         # a comment to the end of the line
    | ^%[^\n]*                        # an escaped line
    | (?P<open>\()  | (?P<close>\))   # a variation
    | \$(?P<nag>\d+)                  # $1, $2 ...
    | (?P<result>1-0|0-1|1/2-1/2|\*)
    | \d+\s*\.+                       # move numbers
    | (?P<word>[^\s{}();$]+)
""", re.VERBOSE | re.MULTILINE)


def games(text):
    """Split a PGN file into (headers, move text) pairs."""
    headers, moves, in_comment = {}, [], False
    for row in text.splitlines():
        header = None if in_comment else HEADER.match(row)
        if header and header.end() == len(row.rstrip()):
            if moves and any(m.strip() for m in moves):
                yield headers, "\n".join(moves)
                headers, moves = {}, []
            headers[header[1]] = re.sub(r"\\(.)", r"\1", header[2])
            continue
        moves.append(row)
        for ch in row:  # a "[" inside a comment is not a new game
            if ch == "{":
                in_comment = True
            elif ch == "}":
                in_comment = False
            elif ch == ";" and not in_comment:
                break
    if any(m.strip() for m in moves):
        yield headers, "\n".join(moves)


MARKS = ("?", "??", "?!")
NAGS = {"2": "?", "4": "??", "6": "?!"}  # the same marks written as numbers


def parse(movetext):
    """The move tree of one game. Each variation keeps its own moves here."""
    root = {"children": [], "comment": "", "mark": ""}
    node, stack = root, []
    opening, before = False, ""  # just after "(", and a comment found there
    for t in TOKEN.finditer(movetext):
        if t["comment"] is not None:
            # Drop Lichess drawings and clocks such as [%cal Gg1f3].
            comment = " ".join(re.sub(r"\[%[^\]]*\]", "", t["comment"]).split())
            if opening:  # it belongs to the first move of the variation
                before = join(before, comment)
            elif node is not root:
                node["comment"] = join(node["comment"], comment)
        elif t["open"]:  # another choice instead of the last move
            stack.append(node)
            node = node.get("parent", root)
            opening, before = True, ""
        elif t["close"]:
            if stack:
                node = stack.pop()
            opening, before = False, ""
        elif t["nag"]:
            if not opening:
                node["mark"] = NAGS.get(t["nag"], node["mark"])
        elif t["result"]:
            break
        elif t["word"]:
            san = t["word"].rstrip("!?")
            mark = t["word"][len(san):]
            mark = mark if mark in MARKS else ""
            san = san.replace("0-0-0", "O-O-O").replace("0-0", "O-O")
            if not san or san in ("e.p.", "+-", "-+", "=") or not re.search(r"[a-hO\-]", san):
                if mark and not opening:  # written apart from its move
                    node["mark"] = mark
                continue
            child = {"san": san, "parent": node, "children": [], "comment": before, "mark": mark}
            node["children"].append(child)
            node, opening, before = child, False, ""
    return root


def join(old, new):
    """Two comments on one move become one. A repeated comment is kept once."""
    return old if not new or new == old else f"{old} {new}".lstrip()


def merge(nodes, conflicts, before):
    """Join variations that start with the same move. Two different comments are noted."""
    found = {}
    for node in nodes:
        same = found.get(node["san"])
        if same is None:
            found[node["san"]] = node
        else:
            if same["comment"] and node["comment"] and same["comment"] != node["comment"]:
                conflicts.append((before, node["san"], same["comment"], node["comment"]))
            for child in node["children"]:
                child["parent"] = same
            same["children"] += node["children"]
            same["comment"] = join(same["comment"], node["comment"])
    return list(found.values())


def variations(movetext, side):
    """Return every path through one game, the warnings for your side, and comment conflicts.

    A path is (moves, comments). A warning is a marked variation of your own move.
    """
    lines, warnings, conflicts, todo = [], [], [], [(parse(movetext), [], [])]
    while todo:
        node, moves, comments = todo.pop()
        children = node["children"]
        if side == ("b" if len(moves) % 2 else "w"):
            # The first child is the main move, not a variation.
            bad = [c for c in children[1:] if c["mark"]]
            children = [c for c in children if c not in bad]
            warnings += [warning(moves, c) for c in bad]
        children = merge(children, conflicts, moves)
        if not children and moves:
            lines.append((moves, comments))
        todo.extend((c, moves + [c["san"]], comments + [c["comment"]]) for c in reversed(children))
    return lines, warnings, conflicts


def warning(after, node):
    """The bad move, then the main reply written after it."""
    mark, moves, comments = node["mark"], [], []
    while node:
        moves.append(node["san"])
        comments.append(node["comment"])
        node = node["children"][0] if node["children"] else None
    return {"after": after, "moves": moves, "mark": mark, "comments": comments}


def line_name(headers, number):
    for key in ("ChapterName", "Opening", "Event"):
        value = headers.get(key, "").strip()
        if value and value != "?":
            if key == "Opening" and headers.get("Variation", "") not in ("", "?"):
                value += ": " + headers["Variation"]
            return value
    return f"Line {number}"


def read_file(path, side):
    raw = path.read_bytes()
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw.decode("latin-1")  # many old PGN files use this
    lines, warnings, problems, conflicts = [], [], [], []
    for number, (headers, movetext) in enumerate(games(text), 1):
        name = line_name(headers, number)
        if headers.get("FEN"):
            problems.append(f"{name}: skipped, it does not start from the first position")
            continue
        paths, bad, clashes = variations(movetext, side)
        for before, san, first, second in clashes:
            after = " ".join(before) or "the start"
            conflicts.append(f'{name}: two comments for {san} after {after}: "{first}" and "{second}"')
        warnings += [w for w in bad if w not in warnings]
        for i, (moves, comments) in enumerate(paths, 1):
            label = f"{name} ({i})" if len(paths) > 1 else name
            lines.append({"name": label, "moves": moves, "note": comments[-1], "comments": comments})
    return lines, warnings, problems, conflicts


def load(folder):
    """All openings: one for each .pgn file in folder/white and folder/black."""
    openings, problems, conflicts = [], [], []
    for directory, side, color in COLORS:
        files = sorted((Path(folder) / directory).glob("*"), key=lambda p: p.name.lower())
        for path in files:
            if path.suffix.lower() != ".pgn" or not path.is_file():
                continue
            key = f"{directory}/{path.name}"
            try:
                lines, warnings, bad, clashes = read_file(path, side)
            except OSError as e:
                problems.append(f"{key}: cannot read it ({e.strerror})")
                continue
            problems += [f"{key}: {p}" for p in bad]
            conflicts += [f"{key}: {c}" for c in clashes]
            if not lines:
                problems.append(f"{key}: no moves found")
                continue
            title = re.sub(r"^\d+\s*[-_]\s*", "", path.stem) or path.stem  # "01-" only sets the order
            openings.append({"key": key, "side": side, "title": f"{color}: {title}",
                             "lines": lines, "warnings": warnings})
    return {"openings": openings, "problems": problems, "conflicts": conflicts}
