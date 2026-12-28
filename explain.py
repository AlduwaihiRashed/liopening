"""Puts the feedback on a bad move into words.

A template does it by default. With --llm-model, a local Ollama model words it instead,
from the same facts, and the template is used if the model fails.
"""
import http.client
import json
import re
import urllib.request

URL = "http://127.0.0.1:11434/api/generate"  # set here, never by the page
TIMEOUT = 15  # seconds; the page shows the verdict while it waits
LONGEST = 400  # characters of an answer from the model
VERDICTS = {"blunder": "Blunder", "mistake": "Mistake", "inaccuracy": "Inaccuracy",
            "ok": "Playable, but not in this lesson"}
SIDES = {"w": ("White", "Black"), "b": ("Black", "White")}  # who moved, who replies
SAN = re.compile(r"(O-O(-O)?|[KQRBN]?[a-h]?[1-8]?x?[a-h][1-8](=[QRBN])?)[+#]?")
SYSTEM = ("You are a chess coach. Explain in at most two short, plain sentences why the move "
          "played is worse. Use only the facts given. Do not name any other move, piece, square "
          "or idea. Do not guess.")

# A proxy from the environment must not be used for an address on this computer.
OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def check(body):
    """The facts from the page, or ValueError.

    POST /api/explain sends side ("w" or "b"), verdict, move, reply, material, lesson and note.
    The response holds text and ai.
    """
    def text(key, pattern, required=False):
        value = body.get(key) or ""
        if not isinstance(value, str) or (value or required) and not pattern.fullmatch(value):
            raise ValueError("bad " + key)
        return value

    facts = {key: text(key, SAN, key == "move") for key in ("move", "reply", "lesson")}
    facts["verdict"], facts["side"] = body.get("verdict"), body.get("side")
    facts["material"], note = body.get("material", 0), body.get("note") or ""
    if (facts["verdict"] not in tuple(VERDICTS) or facts["side"] not in tuple(SIDES)
            or type(facts["material"]) is not int or not -103 <= facts["material"] <= 103
            or not isinstance(note, str) or len(note) > 2000):
        raise ValueError("bad facts")
    facts["note"] = " ".join(note.split())
    return facts


def gain(points):
    """Only points are known, and 5 may be a rook or a knight and two pawns."""
    return "a pawn" if points == 1 else f"material worth {points} pawns"


def template(facts):
    """For example: "Blunder. Black can play Nxe4 and win a pawn." """
    if facts["move"].endswith("#"):
        return "Checkmate. It wins the game, but it is not the lesson move."
    words = VERDICTS[facts["verdict"]] + "."
    reply, material = facts["reply"], facts["material"]
    if facts["verdict"] == "ok" or not reply:
        return words
    words += f" {SIDES[facts['side']][1]} can play {reply}"
    if reply.endswith("#"):
        words += ", which is checkmate"
    elif material > 0:
        words += " and win " + gain(material)
    return words + "."


def prompt(facts):
    mover, other = SIDES[facts["side"]]
    rows = [f"{mover} played {facts['move']}.", f"A chess engine calls it: {facts['verdict']}."]
    if facts["reply"]:
        rows.append(f"{other}'s best reply is {facts['reply']}.")
    if facts["material"] > 0:
        rows.append(f"After that, {other} wins {gain(facts['material'])}.")
    if facts["lesson"]:
        rows.append(f"The lesson move was {facts['lesson']}.")
    if facts["note"]:
        rows.append(f"About the lesson move: {facts['note']}")
    return "\n".join(rows)


def ask(model, text, url=URL, timeout=TIMEOUT):
    """The model's answer, or "" if there is none."""
    body = {"model": model, "system": SYSTEM, "prompt": text, "stream": False, "think": False,
            "keep_alive": "30m", "options": {"temperature": 0, "num_predict": 120}}
    request = urllib.request.Request(url, json.dumps(body).encode(), {"Content-Type": "application/json"})
    try:
        with OPENER.open(request, timeout=timeout) as reply:
            answer = json.loads(reply.read(1_000_000))
        return " ".join(answer["response"].split())
    except (OSError, http.client.HTTPException, ValueError, KeyError, TypeError, AttributeError):
        return ""


def explain(body, model=None, url=URL, timeout=TIMEOUT):
    """{text, ai}: the feedback, and whether a model wrote it."""
    facts = check(body)
    if model and facts["verdict"] != "ok" and not facts["move"].endswith("#"):
        text = ask(model, prompt(facts), url, timeout)
        if text and len(text) <= LONGEST:
            return {"text": text, "ai": True}
    return {"text": template(facts), "ai": False}
