# Liopening roadmap

What we plan to build, in order. Nothing on this page is finished yet.
For what the app does today, see the [README](README.md).

| # | Feature | Status |
|---|---------|--------|
| 1 | [Spaced repetition](#1-spaced-repetition) | **Next** |
| 2 | [Explanations on each move](#2-explanations-on-each-move) | **Next** |
| 3 | [Trouble spots](#3-trouble-spots) | Planned |
| 4 | [Many more openings](#4-many-more-openings) | Planned |
| 5 | [Automatic PGN checks](#5-automatic-pgn-checks) | Planned |

## Next

### 1. Spaced repetition

**Why:** today a move counts as known after 2 right answers in a row, even if
you have not seen it for a month.

- [ ] Save when you last saw each move, and keep a history of your answers
- [ ] Bring each move back after a growing wait, such as 1, 3, 7 and 21 days
- [ ] Ask a missed move again soon
- [ ] Show how many moves are due today, and practice just those
- [ ] Keep the progress people already have

### 2. Explanations on each move

**Why:** knowing why a move is right helps you remember it.

- [ ] Read the comment on every move in a PGN, not only the last one
- [ ] Show the comment when the move is played
- [ ] Make sure a comment never gives away your next move
- [ ] Explain in the README how to write comments

## Planned

### 3. Trouble spots

**Why:** your weak positions need the most practice.

- [ ] List the positions you miss most
- [ ] Add a button to practice only those

### 4. Many more openings

**Why:** everyone should find the openings they play.

- [ ] Add search and grouping, so a long list of openings stays easy to use
- [ ] Add more openings for White and Black

You can help now: see [how to add an opening](README.md#add-an-opening).

### 5. Automatic PGN checks

**Why:** a new file should never break the collection.

- [ ] Check every pull request for illegal moves
- [ ] Warn when two files give different moves for the same position

## Want to help?

Pick an item and open an issue to say you are working on it, so two people do not do the same work.
Start with the ones marked **Next**. New ideas are welcome as issues too.
