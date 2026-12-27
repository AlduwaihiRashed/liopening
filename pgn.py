"""Reads the PGN files in openings/ and turns them into lines of play.

It only reads the text of the files. The page checks that the moves are legal.
Every variation becomes its own line.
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
    | \$\d+                           # $1, $2 ...
    | (?P<result>1-0|0-1|1/2-1/2|\*)
    | \d+\s*\.+                       # move numbers
    | (?P<word>[^\s{}();]+)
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


def variations(movetext):
    """Return every path through one game as (moves, note after the last move)."""
    root = {"children": [], "note": ""}
    node, stack = root, []
    for t in TOKEN.finditer(movetext):
        if t["comment"] is not None:
            # Drop Lichess drawings and clocks such as [%cal Gg1f3].
            note = " ".join(re.sub(r"\[%[^\]]*\]", "", t["comment"]).split())
            if note and node is not root:
                node["note"] = note
        elif t["open"]:  # another choice instead of the last move
            stack.append(node)
            node = node.get("parent", root)
        elif t["close"]:
            if stack:
                node = stack.pop()
        elif t["result"]:
            break
        elif t["word"]:
            san = t["word"].rstrip("!?").replace("0-0-0", "O-O-O").replace("0-0", "O-O")
            if not san or san in ("e.p.", "+-", "-+", "=") or not re.search(r"[a-hO\-]", san):
                continue
            child = next((c for c in node["children"] if c["san"] == san), None)
            if child is None:
                child = {"san": san, "parent": node, "children": [], "note": ""}
                node["children"].append(child)
            node = child

    out, todo = [], [(root, [])]
    while todo:
        node, path = todo.pop()
        if node is not root:
            path = path + [node["san"]]
            if not node["children"]:
                out.append((path, node["note"]))
        todo.extend((c, path) for c in reversed(node["children"]))
    return out


def line_name(headers, number):
    for key in ("ChapterName", "Opening", "Event"):
        value = headers.get(key, "").strip()
        if value and value != "?":
            if key == "Opening" and headers.get("Variation", "") not in ("", "?"):
                value += ": " + headers["Variation"]
            return value
    return f"Line {number}"


def read_file(path):
    raw = path.read_bytes()
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw.decode("latin-1")  # many old PGN files use this
    lines, problems = [], []
    for number, (headers, movetext) in enumerate(games(text), 1):
        name = line_name(headers, number)
        if headers.get("FEN"):
            problems.append(f"{name}: skipped, it does not start from the first position")
            continue
        paths = variations(movetext)
        for i, (moves, note) in enumerate(paths, 1):
            label = f"{name} ({i})" if len(paths) > 1 else name
            lines.append({"name": label, "moves": moves, "note": note})
    return lines, problems


def load(folder):
    """All openings: one for each .pgn file in folder/white and folder/black."""
    openings, problems = [], []
    for directory, side, color in COLORS:
        files = sorted((Path(folder) / directory).glob("*"), key=lambda p: p.name.lower())
        for path in files:
            if path.suffix.lower() != ".pgn" or not path.is_file():
                continue
            key = f"{directory}/{path.name}"
            try:
                lines, bad = read_file(path)
            except OSError as e:
                problems.append(f"{key}: cannot read it ({e.strerror})")
                continue
            problems += [f"{key}: {p}" for p in bad]
            if not lines:
                problems.append(f"{key}: no moves found")
                continue
            title = re.sub(r"^\d+\s*[-_]\s*", "", path.stem) or path.stem  # "01-" only sets the order
            openings.append({"key": key, "side": side, "title": f"{color}: {title}", "lines": lines})
    return {"openings": openings, "problems": problems}
