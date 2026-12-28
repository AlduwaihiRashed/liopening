# Learn mode — remaining work

Start with the material calculation. Both the default explanation and LFM3 use it.
Keep Learn sessions in memory, preserve Practice progress and move IDs, and keep
Python as the only required runtime. Stockfish and Ollama stay optional.

**Left:** the human PGN review (section 4) and the release commits (section 5).
LFM3 was not accepted; see [LFM3_TRIAL.md](LFM3_TRIAL.md). The authored warning for
`5...Nxe4??` was added. Space on a button reached with Tab still needs a check by hand.

## 1. Fix misleading chess feedback

- [x] Fix `facts()` in `web/learn.js` and add a deterministic regression test.
  After `1.e4 e5 2.Nf3 Nc6 3.Bc4 Bc5 4.Bxf7+`, replay the fixed continuation
  `4...Kxf7 5.Nxe5+ Nxe5 6.Qh5+ Kf8 7.Qxe5`. The check and king move make
  the code stop counting before White recaptures. Black ends **one** pawn ahead.
  Both the template and the model input must reflect that. Omit the gain when
  an exchange is unresolved. Test a simple capture and an immediate mate too.
- [x] Correct the six castling notes in `openings/black/03-vs Nf3.pgn` (lines
  19, 30, 93) and `openings/black/04-vs c4 and others.pgn` (lines 8, 79, 89).
  The knight on f6 blocks the f8 rook. The e6 pawn defends f5. Explain that
  the rook can support f5 once the knight moves.

## 2. Evaluate LFM3-1.7B through local Ollama

- [x] Use [Ollama’s lfm3:1.7b](https://ollama.com/library/lfm3:1.7b) for
  the next trial. Use the existing `--llm-model` option. Keep AI off by default.

  ```sh
  ollama pull lfm3:1.7b
  python3 app.py --llm-model lfm3:1.7b
  ```

- [x] Compare LFM3 with the corrected template on the 20 cases below. For
  each case, judge the last move with Stockfish. Generate the page’s facts
  once and pass the same facts to both versions of `explain.explain`.
  Test directly because the UI switches lines for some repertoire moves.
  Record both texts, factual errors, response times and fallback count.
  Count a timeout separately from a successful model answer.
- [x] Check that the model only rewords supplied facts. Stockfish owns the
  verdict. Watch for invented captures, reversed sides and confusing material
  value with actual pawns. In case 3 the f6 pawn attacks e5. In case 16 White
  has `4.Qxf7#`. In case 20 use the fixed continuation from section 1.
- [x] Recommend LFM3 only if it improves the explanations without adding chess
  errors. Otherwise retain the template and record the reason. Verify the
  template appears on timeout, invalid output or unavailable Ollama, and that
  only model-written text carries “Written by AI, may be wrong”. Keep the
  server address local and fixed. Preserve written warnings over engine feedback.

<details>
<summary>20 trial positions in order, one line per case</summary>

```text
e4 e5 Nf3 Nc6 Nxe5
e4 e5 Nf3 Nc6 Bb5 a6 Bxc6 dxc6 Nxe5
e4 e5 Nf3 f6
e4 e5 Nf3 Nc6 Bb5 a6 Ba4 b5 Bb3 Na5 Bxf7+
e4 e5 Nf3 Nc6 Bb5 Qh4
e4 e5 Nf3 Nc6 Bb5 a6 Bxa6
e4 e5 Nf3 Nc6 Bb5 a6 Ba4 Nf6 O-O Nxe4 Nxe5
e4 e5 Nf3 Qg5
e4 c5 c3 Nf6 e5 Ne4
e4 d5 exd5 Qxd5 Nc3 Qe4+
e4 e5 Nf3 Nc6 Bb5 a6 Ba4 Nf6 Nxe5
e4 e5 Nf3 Nc6 Bb5 a6 Ba4 Nf6 O-O Be7 Re1 b5 Bxb5
e4 e6 d4 d5 e5 c5 c3 Nc6 Ba6
e4 c6 d4 d5 e5 Bf5 Qg4
e4 d5 exd5 Qxd5 Nc3 Qa5 b4
e4 e5 Qh5 Nc6 Bc4 Nf6
f3 e5 g4
e4 e5 Bc4 Nc6 Qf3 d6
e4 e5 Nf3 Nc6 Bc4 Nd4 Nxe5
e4 e5 Nf3 Nc6 Bc4 Bc5 Bxf7+
```

</details>

## 3. Fix input and error handling

- [x] In the `web/learn.js` keyboard handler, make Space toggle autoplay
  after a pointer click on Next or a board square. It currently advances
  again or activates the square. Test both cases in a browser. Preserve
  keyboard access to focused controls and normal typing in search.
- [x] In `pgn.py`, split adjacent numeric annotations from move text.
  Add tests for `1. e4 (1. f3$4 {Bad}) e5 2. Nf3 *` and the spaced form.
  Test `$2`, `$4` and `$6`. Each marked variation on the learner’s side
  must become a warning and stay out of Practice.
- [x] Preserve conflicting comments before `pgn.py` merges sibling moves.
  Make `node check.js` warn on `1. e4 {A} (1. e4 {B}) e5 2. Nf3 *`.
  Test that identical comments merge without a warning.
- [x] Tighten `engine.check_fen()`. Reject duplicate castling rights such as
  `KKKK` and fullmove number `0` before starting Stockfish. Add negative tests.
- [x] In `engine.py` and `app.py`, distinguish an engine failure from invalid
  input. Simulate a legal starting move with a fake engine returning
  `bestmove e2e4` without a score. Expect HTTP 503 and the engine-help message.
  Keep HTTP 400 for malformed requests, illegal moves and terminal positions.

## 4. Review content and the Practice change

- [x] Document the intentional correction in `openings/black/02-vs d4.pgn`.
  Keep `5...Nxe4` after `1.d4 f5 2.c4 Nf6 3.Nc3 e6 4.e4 fxe4 5.Nxe4`.
  Stockfish rated the former `5...Be7` a blunder. The change to “c4 and e4”
  and removal of “Dutch - early e4” account for 215 → 214 lines and
  670 → 667 Practice prompts against `b9ccedf`. Four old prompts retire and
  one new prompt appears. Leave old scores intact and verify no further ID
  changes from comment or warning edits.
- [ ] Get a human accuracy and style review of the five PGNs, starting with
  Black vs Nf3. Check tactical claims and that each end note explains its last
  move. Keep instructive opponent mistakes as lines. For repertoire choices,
  review `6...d5` in “c4 and Bf4” first. It remained an inaccuracy in the
  longer search. The flags for `6...d5` in “c4 and Bg5” and `1...f5` against
  `1.b3` varied with search time. Avoid changing moves solely on a short search.
- [x] Decide whether to include authored warnings. The bundled files have
  none. One useful candidate is `5...Nxe4??` in “2.e4 (the trap line)” in
  Black vs Nf3, where `6.Qh5+ g6 7.Qxg6#` follows. If added, verify the
  explanation with the engine on and off and keep the variation out of Practice.

## 5. Documentation and release

- [x] Update `README.md` with Learn controls, what stays unsaved, per-move
  comments, warning examples, Stockfish setup via `LIOPENING_STOCKFISH` or
  `PATH`, and the LFM3 trial decision. Document the optional setup if accepted.
  Correct the claim that every variation becomes a line.
- [x] Align the documented `POST /api/explain` contract with the page and
  server. Include `side` (`w` or `b`) alongside `verdict`, `move`, `reply`,
  `material`, `lesson` and `note`. The response contains `text` and `ai`.
- [x] Update `ROADMAP.md` when ready. Mark Learn complete, describe mistakes
  as “show them, never record them”, and reconcile the separate explanations item.
- [ ] Include the pending integrations and untracked `engine.py`, `explain.py`,
  `test_engine.py`, `test_explain.py` and `test_pgn.py` in the release commits.
  Keep each PGN in its own reviewed commit. Exclude unrelated nested worktrees.
- [ ] Run `python3 -m unittest` before each commit. Verify the release from a
  clean checkout with `python3 -m unittest`, `node check.js` and
  `git diff --check`. Consider running the Python tests in CI alongside the PGN check.
