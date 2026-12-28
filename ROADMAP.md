# Liopening roadmap

The table shows the proposed build order. A ticked box is finished.
For what the app does today, see the [README](README.md).

Priority reflects what to tackle first. **High** items come first, **Medium**
items follow, and **Low** items can wait. Within each priority, follow the
table order. Item numbers stay stable so contributors can reference them.

Size estimates cover the remaining work for each feature. **S** means a
focused change, **M** spans several related changes, **L** adds a section
or crosses several parts of the app, and **XL** involves multiple systems
or platforms.

| # | Feature | Status | Priority | Size |
|---|---------|--------|----------|------|
| 6 | [Learn mode](#6-learn-mode) | Done | High | L |
| 10 | [Puzzles and tactics](#10-puzzles-and-tactics) | **Next** | High | L |
| 2 | [Explanations on each move](#2-explanations-on-each-move) | In progress | High | S |
| 7 | [Lichess-style board controls and sound](#7-lichess-style-board-controls-and-sound) | Planned | High | M |
| 8 | [One-click desktop app](#8-one-click-desktop-app) | Planned | Medium | XL |
| 9 | [Account linking and game analysis](#9-account-linking-and-game-analysis) | Planned | Low | XL |
| 4 | [Many more openings](#4-many-more-openings) | Planned | Low | L |

## Next

### 10. Puzzles and tactics

- [ ] Add a Puzzles section with filters for game phase, theme, and difficulty
- [ ] Include middlegame tactics such as forks, pins, discovered attacks, and mating combinations
- [ ] Include endgame puzzles on opposition, pawn promotion, and rook endings
- [ ] Support multi-move solutions with opponent replies, retries, and a solution replay

## Planned

### 2. Explanations on each move

**Why:** knowing why a move is right helps you remember it.

Learn mode already reads and shows the comment on every move. Practice does not yet.

- [x] Read the comment on every move in a PGN, not only the last one
- [ ] Show the comment in Practice when the move is played
- [ ] Make sure a comment never gives away your next move in Practice
- [x] Explain in the README how to write comments

### 7. Lichess-style board controls and sound

- [ ] Let you draw and clear arrows on the board, sharing the arrow display with Learn mode
- [ ] Let you queue a premove during the opponent's turn, cancel it, and play it only if legal after the reply
- [ ] Add sounds for moves, captures, and checks, with a mute control

### 8. One-click desktop app

- [ ] Package the app and its dependencies for Windows, macOS, and Linux so users need no separate Python installation
- [ ] Open the board in its own app window with one click, without launching a browser or requiring a terminal
- [ ] Test offline startup and access to existing openings and practice progress on each platform

### 9. Account linking and game analysis

- [ ] Let players optionally link a chess account, import past games, and disconnect while keeping offline practice available
- [ ] Add a Game Analysis section where players can replay a game and see where a chess engine found mistakes
- [ ] Let players retry each position before revealing the engine's suggested move and continuation
- [ ] Compare the played line with the suggested line on the board so players can see the consequences

### 4. Many more openings

**Why:** everyone should find the openings they play.

- [ ] Add search and grouping, so a long list of openings stays easy to use
- [ ] Add more openings for White and Black

You can help now: see [how to add an opening](README.md#add-an-opening).

## Done

### 6. Learn mode

Explore an opening at your own pace until you can picture the line.

- [x] Add a separate Learn section where you can choose an opening and line
- [x] Draw an arrow for the next move and let you play it or step through both sides
- [x] Let you go back, replay a line, or switch variations at any position where they branch
- [x] Show mistakes, never record them: the session stays in memory, and practice progress and review dates do not change

## Want to help?

Pick an item and open an issue to say you are working on it, so two people do not do the same work.
Start with the ones marked **Next**. New ideas are welcome as issues too.
