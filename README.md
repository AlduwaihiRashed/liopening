# Liopening

A free, open source web app to practice chess openings. It is for everyone.

It runs on your own computer, works without internet, and needs no account.

## What you can do

- Play through your opening lines against the replies in your PGN files.
- Practice full lines, random positions, or one line again and again.
- See how many moves you know. A move is known when you get it right 2 times in a row.
- Reset your progress for one line, one opening, or everything.
- Add your own openings by putting a PGN file in a folder.

## What is coming

**Next:** spaced repetition, and explanations on each move.
After that: trouble spots, many more openings, and automatic PGN checks.
See the [roadmap](ROADMAP.md) for details and how to help.

## Start

You need [Python](https://www.python.org/downloads/) 3.8 or newer. There is nothing else to install.

1. Get the code: `git clone` this repository, or download it and unzip it.
2. Start the app:
   - **Windows:** double-click `start-windows.bat`
   - **Mac and Linux:** run `python3 app.py` in the folder
3. Your browser opens by itself. Keep the terminal window open while you practice.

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
  Lichess can be used as it is.
- A comment after the last move is shown when you finish the line.
- Games that start from a custom position (`FEN`) are skipped.
- If a move is not legal, the page tells you which file and line to check.

A small example:

```
[Event "Italian Game"]

1. e4 e5 2. Nf3 Nc6 3. Bc4 Bc5 (3... Nf6 4. d3) 4. c3 *
```

### Share your openings

Pull requests with new PGN files are welcome, so everyone who installs
Liopening gets them. Please share only lines that you wrote yourself or that
you are allowed to publish.

## Your progress

It is saved in `progress.json`, next to `app.py`. It stays on your computer and git ignores it.

- **Reset some:** open "All lines" in the app. Use "Reset opening", or the ↺ button next to a line.
  Moves that other lines share are reset for them too.
- **Reset everything:** "Reset all progress" at the bottom of the same list,
  or stop the app and delete `progress.json`.
- **Back up:** copy `progress.json`.

The app also remembers which openings you turned on. Your browser keeps that.

## License and credits

The code and the PGN files are under the [MIT License](LICENSE). These parts have their own licenses:

- Chess pieces: Colin M.L. Burnett and others,
  [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/),
  changed by shaack for [cm-chessboard](https://shaack.com/projekte/cm-chessboard/)
- Chess rules: [chess.js](web/chess.js-LICENSE.txt)
- Font: [Rubik](web/rubik-LICENSE.txt)
