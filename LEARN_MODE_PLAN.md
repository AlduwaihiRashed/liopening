# Learn mode plan

Learn mode is for knowing **why** each move is played. Practice stays for remembering it.

Work through the steps in order. Each one leaves the app working and ends with a commit.
Tick the boxes as you go.

## Rules for every step

- Learn mode saves nothing: no scores, history or review dates, and nothing in the browser.
- The app still needs only Python. Stockfish and Ollama are optional extras.
- Without them there are no errors or warnings on screen, only the message below.
- Practice behaves as it does today.
- `python3 -m unittest` passes before each commit.

## How it behaves

**List.** A `Practice | Learn` switch in the header. Learn shows one tab per opening, a search
box, and lines grouped by the part of the name before ` - ` or `: `. Each row has the name
and first moves. One click starts the line. Enter opens the first search result.

**Lesson.** Board on the left, explanation top right. Under it: line name, move list,
`Back`, `Next`, `Play`, `All lines`. On a phone the explanation goes under the board.

- An arrow shows the next move, and the panel says why it is played.
- You play your move. The reply gets its own arrow and explanation and waits for you:
  press `Next` or `→`, or drag it.
- Where lines split, "Other moves here" lists each move with its line name.
- A move with no comment says "No explanation yet".

**When you play something else**

| You play | What happens |
|---|---|
| A move from another line at this position | Switches to that line and says its name. Not red. |
| Any other move | Red square and feedback. You can keep playing. `Back to lesson` returns. |

**Feedback on a red move**

| Situation | What the panel says |
|---|---|
| The PGN has a warning for it | The written `?`/`??` mark and reason, engine on or off. |
| Stockfish and Ollama on | Verdict, then the reason worded by the model. |
| Only Stockfish on | Verdict and a template: "Blunder. Black can play Nxe4 and win a pawn." |
| Stockfish off (Ollama on or off) | "Not in this lesson. Enable the engine to get feedback." and a short "How?" note: install Stockfish, restart the app. |

The panel always names the current line. If the move reaches a position that another line
has, it names that line too. Ollama alone gives no feedback, because a small model cannot
judge a chess move reliably.

**Keys.** `→` next, `←` back, `↑` `↓` switch branch, `Space` play or pause, `Home` restart.
Ignored while typing in the search box.

**Autoplay.** Plays both sides. The pause grows with the length of the explanation.
Any click or move stops it.

## Data

**Comments** are written after a move in the PGN: `3. Bb5 {Puts pressure on the knight that guards e5.}`
A move shared by many lines is explained once. The key is side, position and move, so
transpositions share it. Comments must not change the move ids used for saved progress.

**Warnings** are variations marked `?`, `??` or `?!` (or `$2`, `$4`, `$6`) **on your side**:
`3. Bc4 (3. Nxe5?? {Gives a knight for a pawn.} 3... Nxe5) 3... Bc5`.
They are not lines and Practice never quizzes them. A marked move that is not a variation
stays in its line. Opponent mistakes stay normal lines. No file has marks today.

**`pgn.load`** returns:

```
opening: {key, side, title, lines: [...], warnings: [...]}
line:    {name, moves, note, comments}   comments: one string per move, "" if none
warning: {after, moves, mark, comments}  after: moves before; moves: bad move, then any reply
```

## Server API

| Request | Body | Reply |
|---|---|---|
| `GET /api/features` | | `{engine, llm}` |
| `POST /api/judge` | `{fen, move}` (move in UCI) | `{verdict, line}`: `blunder`, `mistake`, `inaccuracy` or `ok`, and the engine reply in UCI |
| `POST /api/explain` | `{verdict, move, reply, material, lesson, note}` | `{text}` |

- Verdict: compare winning chances before and after, `2 / (1 + exp(-0.00368208 * cp)) - 1`
  from the mover's side. A drop of 0.1 is an inaccuracy, 0.2 a mistake, 0.3 a blunder.
  A forced mate counts as 1 or -1. `ok` reads "Playable, but not in this lesson".
- The page works out captures and material with `chess.js`; the server has no chess library.
- Engine missing or failing returns 503, and the page shows the "enable the engine" message.

## Steps

### 1. Split the board
- [ ] Move squares, pieces, drag, tap and keyboard input from `index.html` to `web/board.js`:
      `createBoard(element, {canMove, targets, onMove})` with `set`, `mark`, `unmark`, `select`
- [ ] Add an arrow layer: `arrows([{from, to, kind}])`, drawn in SVG, ignoring the pointer
- [ ] Practice uses `board.js`
- **Check by hand:** tap, drag, keyboard, Black's flipped board, hint, show answer, all four modes.

### 2. Read comments and warnings
- [ ] `pgn.py`: keep a comment for each move
- [ ] Fix comments at the start of a variation, which now land on the previous move.
      Attach them to the variation's first move
- [ ] Keep move marks and return warnings apart from lines
- [ ] `check.js`: check warning moves are legal; warn when a move has two different comments,
      or a warning move is also a lesson move
- [ ] `test_pgn.py`: comments, variation-start comments, marks, unchanged line names
- **Check:** the five files give the same line names and moves as before (compare before and after).

### 3. Learn list and lesson
- [ ] Header switch and Learn layout. `web/learn.js` with the list and search
- [ ] Pass `comments` and `warnings` through `build()`
- [ ] Arrow, explanation, playing both sides, move list, branches, keys
- [ ] Entering Learn cancels Practice timers (`gen++`). A finished save must not restart
      Practice while Learn is open (`send()` calls `start()` when idle)
- **Check:** every line opens and reaches its end. `sha256sum practice.db` is the same
  before and after a Learn session.

### 4. Sample explanations
- [ ] Draft comments for `black/03-vs Nf3.pgn` (166 moves), checked against Stockfish
- [ ] Rewrite end notes that describe a whole line rather than the last move
- [ ] List lesson moves the engine dislikes, so you decide whether to keep them
- [ ] **You review the style before anything else is drafted**

### 5. Free analysis
- [ ] Off-lesson moves in red, both sides playable, `←` undoes, `Back to lesson`
- [ ] Written warnings, line names, transpositions
- [ ] The "enable the engine" message
- **Check:** play a warned move, an unknown move and another line's move.

### 6. Stockfish
- [ ] `engine.py`: one Stockfish process over UCI, found through `LIOPENING_STOCKFISH` then `PATH`,
      a time limit per search, restart if it dies, its own lock (not the database lock)
- [ ] `/api/features` and `/api/judge`. Accept only a well-formed FEN and UCI move, with no
      line breaks, so no other command can reach the engine
- [ ] Template feedback and a reply arrow. Drop late replies after you move on
- [ ] `test_engine.py` with a fake engine: verdicts, mate scores, bad input, missing engine
- **Check:** feedback appears in about a second. Start with `LIOPENING_STOCKFISH=/nonexistent`
  to see the message.

### 7. Ollama
- [ ] Trial first: 20 bad moves through `qwen3.5:4b`, `qwen3:4b` and `gemma4:e4b`,
      compared with the template. **If they add chess errors, stop here and keep the template**
- [ ] `explain.py`: `python3 app.py --llm-model NAME`, off by default, local address set by
      the app and never by the page, short timeout, falls back to the template
- [ ] Give the model only the facts in `/api/explain`. Label it "Written by AI, may be wrong"
- [ ] `test_explain.py` with a fake model

### 8. Autoplay
- [ ] `Play`/`Pause` and `Space`. Stops at the end of the line, on any input and on leaving

### 9. Finish
- [ ] Draft the other four files, one commit each, you review each
- [ ] README: Learn mode, writing comments and warnings, enabling the engine and the model
- [ ] ROADMAP: tick Learn mode, and change "never flag mistakes" to "show them, never record them"

## Before step 1

- [ ] Commit your current work, apart from this plan, so the steps start clean
- [ ] Install Node, needed to run `check.js` in step 2

Already in place: Stockfish 19, Ollama with the three models, and passing tests.
