# Liopening

A free, open source web app to practice chess openings. It is for everyone.

It runs on your own computer, works without internet, and needs no account.

## What you can do

- Play through your opening lines against the replies in your PGN files.
- Move by tapping, dragging or with the keyboard.
- Stuck? Ask for a hint or the answer. After 3 wrong tries the answer is shown.
- Practice full lines, random positions, trouble spots, or one line again and again.
- Open **Trouble spots** to see the positions you miss most and practice only those.
- Moves come back after 1, 3, 7 and then 21 days. A missed move starts over. Due moves come first, then new ones.
- Choose **Due today** to practice only moves due or overdue in the openings you turned on. Shared moves count once. Practice stops when the count reaches zero.
- A missed move comes back after 1 to 4 other rounds, or sooner if you run out of other reviews.
- See how many moves you know and how you did today. A move is known when you get it right 2 times in a row.
- Reset your progress for one line, one opening, or everything.
- Add your own openings by putting a PGN file in a folder.
- Study a line in **Learn** before you practice it.

## Learn mode

Choose **Learn**, then search for a line by name or move. An arrow shows the next move of the
lesson, with its comment. Play it on the board, step through both sides, or press Play.

| Key | What it does |
|-----|--------------|
| ← → | Back and Next |
| ↑ ↓ | Switch branch, where lines part |
| Space | Play or pause |
| Home | Restart the line |

You may also try a move that is not in the lesson. The page says so and lets you go on, or
return to the lesson. Learn saves nothing: your place is forgotten when you close the page,
and your practice progress and review dates do not change.

### Feedback on other moves (optional)

A warning written in the PGN file is shown first. Other moves are judged by
[Stockfish](https://stockfishchess.org/download/) if you have it. Install it so that
`stockfish` is on your `PATH`, or set `LIOPENING_STOCKFISH` to the program's full path, then
restart Liopening. The verdict and the best reply come from the engine.

`python3 app.py --llm-model NAME` lets a local [Ollama](https://ollama.com/) model word the
reason instead. It is off by default and **not recommended**: in our
[trial of LFM3-1.7B](LFM3_TRIAL.md), most of the answers it showed added chess errors.
The built-in text is used if the model is unavailable, too slow or answers with too much.
Text written by a model is marked "Written by AI, may be wrong".

## What is coming

**First:** puzzles and tactics, explanations on each move,
and Lichess-style board controls and sound.
After that: a one-click desktop app.
Later: game analysis and many more openings.
See the [roadmap](ROADMAP.md) for details and how to help.

## Start

You need [Python](https://www.python.org/downloads/) 3.8 or newer. There is nothing else to install.

1. Get the code: `git clone` this repository, or download it and unzip it.
2. Open a terminal in the folder and start the app:
   - **Windows:** `py app.py`
   - **Mac and Linux:** `python3 app.py`
3. Your browser opens by itself. Keep the terminal window open while you practice.
   Press Ctrl+C to stop.

The app is at `http://127.0.0.1:8765/`, or the next free port if that one is taken.
The terminal shows the address. To start without opening a browser, add `--no-browser`.

## Add an opening

Put a `.pgn` file in one of these folders, then reload the page:

```
openings/
  white/   openings you play as White
  black/   openings you play as Black
```

- **One file is one opening.** The file name is its title. A number in front,
  like `01-`, only sets the order and is not shown.
- **One game is one line.** Its name comes from the `ChapterName`, `Opening` or `Event` tag.
- **Variations work.** Each one becomes its own line, so a study exported from
  Lichess can be used as it is. The exception is a variation of your own move marked
  `?`, `??` or `?!` (or `$2`, `$4`, `$6`): it is a warning, shown in Learn and never practiced.
- **Comments** in `{braces}` explain the move before them. Learn shows each one. The comment
  after the last move is also shown when you finish the line in Practice.
- Games that start from a custom position (`FEN`) are skipped.
- If a move is not legal, the page tells you which file and line to check.

A small example:

```
[Event "Italian Game"]

1. e4 {Takes the centre.} e5 2. Nf3 Nc6 3. Bc4 Bc5 (3... Nf6 4. d3) 4. c3 *
```

As White, a warning against grabbing the pawn looks like this:

```
1. e4 e5 2. Nf3 Nc6 3. Bc4 (3. Nxe5?? {This gives up a knight for a pawn.} Nxe5) Bc5 *
```

### Share your openings

Pull requests with new PGN files are welcome, so everyone who installs
Liopening gets them. Please share only lines that you wrote yourself or that
you are allowed to publish.

GitHub checks the PGN files on every pull request. The check fails on a move that
is not legal, and on a file or line that the app cannot use. It warns when two
files give you different moves for the same position, or one move has two different
comments. To run it yourself, install
[Node.js](https://nodejs.org/) and run `node check.js`. You do not need Node.js
to use the app.

## Tests

Run `python3 -m unittest` and, with Node.js, `node test_learn.js` and `node check.js`.

The page asks the server for the reason behind a verdict with `POST /api/explain`, as JSON:
`side` (`w` or `b`, who moved), `verdict` (`blunder`, `mistake`, `inaccuracy` or `ok`), `move`,
`reply`, `lesson` (moves in SAN; of these fields `side`, `verdict` and `move` are required), `material` (points the opponent
wins) and `note` (the lesson move's comment). The answer is `{"text": ..., "ai": true or false}`.

## Your progress

It is saved in `practice.db`, an SQLite database next to `app.py`. It stays on your computer and git ignores it.
For each move it keeps when you last answered it, when it comes back, and every answer you gave.

If you have a `progress.json` from an earlier version, it is copied into the database
on the first start and renamed to `progress.json.old`. Moves without a review date
are due right away. You keep your streaks and misses.

- **Reset some:** open "All lines" in the app. Use "Reset opening", or the ↺ button next to a line.
  Moves that other lines share are reset for them too.
  Your past answers stay in the database.
- **Reset everything:** "Reset all progress" at the bottom of the same list,
  or stop the app and delete `practice.db`.
- **Back up:** stop the app, then copy `practice.db`.

The app also remembers which openings you turned on. Your browser keeps that.

## License and credits

The code and the PGN files are under the [MIT License](LICENSE). These parts have their own licenses:

- Chess pieces: Colin M.L. Burnett and others,
  [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/),
  changed by shaack for [cm-chessboard](https://shaack.com/projekte/cm-chessboard/)
- Chess rules: [chess.js](web/chess.js-LICENSE.txt)
- Font: [Rubik](web/rubik-LICENSE.txt)
