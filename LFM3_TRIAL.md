# LFM3-1.7B trial

`lfm3:1.7b` (Ollama 0.40.26, mostly on the CPU of a laptop with 12 threads), compared with the
template on 20 positions. Stockfish 19 judged each last move with the app's settings. The facts
were made once by `facts()` in `web/learn.js` and given to both.

## Decision: keep the template

- 9 answers were longer than the 400 characters allowed (406 to 578), so the template was shown.
- 10 answers were shown. 7 of them add chess errors. 3 add nothing the template does not say.
- 1 position was playable, so the model was not asked. No request timed out.
- Shown answers took 2.6 to 4.9 seconds.

`--llm-model` stays available and off by default.

Case 20 uses the fixed continuation `4...Kxf7 5.Nxe5+ Nxe5 6.Qh5+ Kf8 7.Qxe5`. The engine's own
line in that run made it 2 points. Engine lines, and so these figures, can differ between runs.

## 1. `e4 e5 Nf3 Nc6 Nxe5`

Verdict: blunder. Reply: Nxe5. Material: 2. Result: fallback, 5.28 s.

- Template: Blunder. Black can play Nxe5 and win material worth 2 pawns.
- LFM3: the template was shown.

## 2. `e4 e5 Nf3 Nc6 Bb5 a6 Bxc6 dxc6 Nxe5`

Verdict: inaccuracy. Reply: Qd4. Material: 0. Result: model, 4.32 s.

- Template: Inaccuracy. Black can play Qd4.
- LFM3: White’s Nxe5 sacrifices a pawn for a piece that Black can immediately challenge with Qd4, giving White a winning attack and exposing the pawn on e5 to capture. The engine flags this as inaccuracy because the position after 1…Qd4 is far superior for White. **Answer:** White’s Nxe5 is worse than its own safety; Black’s Qd4 wins material and control.
- Errors: Invents a sacrifice and a winning attack, and gives Black's gain to both sides.

## 3. `e4 e5 Nf3 f6`

Verdict: mistake. Reply: Nxe5. Material: 1. Result: model, 2.94 s.

- Template: Mistake. White can play Nxe5 and win a pawn.
- LFM3: The engine labels Black’s f6 as a mistake because it creates an immediate tactical loss for Black; White can capture on e5 with the knight and then win a pawn. Therefore playing …f6 is inferior to the winning line Nxe5.
- Errors: None serious.

## 4. `e4 e5 Nf3 Nc6 Bb5 a6 Ba4 b5 Bb3 Na5 Bxf7+`

Verdict: inaccuracy. Reply: Kxf7. Material: 1. Result: fallback, 5.99 s.

- Template: Inaccuracy. Black can play Kxf7 and win a pawn.
- LFM3: the template was shown.

## 5. `e4 e5 Nf3 Nc6 Bb5 Qh4`

Verdict: blunder. Reply: Nxh4. Material: 9. Result: fallback, 5.53 s.

- Template: Blunder. White can play Nxh4 and win material worth 9 pawns.
- LFM3: the template was shown.

## 6. `e4 e5 Nf3 Nc6 Bb5 a6 Bxa6`

Verdict: blunder. Reply: Rxa6. Material: 2. Result: fallback, 5.96 s.

- Template: Blunder. Black can play Rxa6 and win material worth 2 pawns.
- LFM3: the template was shown.

## 7. `e4 e5 Nf3 Nc6 Bb5 a6 Ba4 Nf6 O-O Nxe4 Nxe5`

Verdict: inaccuracy. Reply: Nxe5. Material: 2. Result: fallback, 4.66 s.

- Template: Inaccuracy. Black can play Nxe5 and win material worth 2 pawns.
- LFM3: the template was shown.

## 8. `e4 e5 Nf3 Qg5`

Verdict: blunder. Reply: Nxg5. Material: 8. Result: model, 3.9 s.

- Template: Blunder. White can play Nxg5 and win material worth 8 pawns.
- LFM3: Black’s queen on g5 is a fatal tactical mistake; Black loses the queen and gives up material by allowing White to capture her with the knight on f3 (or similar). The resulting position lets White seize an entire pawn chain for a total of eight pawns, which is far more valuable than any defensive advantage Black might have had. Hence the engine labels it a blunder.
- Errors: Says eight pawns are won. It is material worth 8 points.

## 9. `e4 c5 c3 Nf6 e5 Ne4`

Verdict: blunder. Reply: d3. Material: 2. Result: model, 4.14 s.

- Template: Blunder. White can play d3 and win material worth 2 pawns.
- LFM3: Black’s “Nd5” gives White a solid central presence and prevents Black from placing a knight on c3 (the square behind his own pawn). That blocks the very line of attack that would have let Black strike back with a knight, so after White replies d3 he gains two extra pawns while keeping the center safe. Thus the lesson move is far stronger than the earlier blunder of Ne4.
- Errors: Reverses the sides and invents a plan around c3.

## 10. `e4 d5 exd5 Qxd5 Nc3 Qe4+`

Verdict: blunder. Reply: Nxe4. Material: 9. Result: model, 3.77 s.

- Template: Blunder. White can play Nxe4 and win material worth 9 pawns.
- LFM3: The queen’s capture on e4 leaves Black’s king exposed to a forced check and gives White immediate winning chances; the engine labels this as a blunder because it sacrifices the queen for a position where Black cannot stop the attack. The best response Nxe4 removes the threat and secures the pawn advantage, leading to White’s win of nine pawns.
- Errors: Invents a queen capture and a forced check, and calls the points nine pawns.

## 11. `e4 e5 Nf3 Nc6 Bb5 a6 Ba4 Nf6 Nxe5`

Verdict: blunder. Reply: Nxe5. Material: 2. Result: fallback, 5.83 s.

- Template: Blunder. Black can play Nxe5 and win material worth 2 pawns.
- LFM3: the template was shown.

## 12. `e4 e5 Nf3 Nc6 Bb5 a6 Ba4 Nf6 O-O Be7 Re1 b5 Bxb5`

Verdict: blunder. Reply: axb5. Material: 0. Result: fallback, 5.84 s.

- Template: Blunder. Black can play axb5.
- LFM3: the template was shown.

## 13. `e4 e6 d4 d5 e5 c5 c3 Nc6 Ba6`

Verdict: blunder. Reply: bxa6. Material: 3. Result: fallback, 5.54 s.

- Template: Blunder. Black can play bxa6 and win material worth 3 pawns.
- LFM3: the template was shown.

## 14. `e4 c6 d4 d5 e5 Bf5 Qg4`

Verdict: blunder. Reply: Bxg4. Material: 9. Result: fallback, 6.96 s.

- Template: Blunder. Black can play Bxg4 and win material worth 9 pawns.
- LFM3: the template was shown.

## 15. `e4 d5 exd5 Qxd5 Nc3 Qa5 b4`

Verdict: inaccuracy. Reply: Qxb4. Material: 1. Result: model, 4.91 s.

- Template: Inaccuracy. Black can play Qxb4 and win a pawn.
- LFM3: White’s b4 is flagged as inaccurate by the engine, so it gives Black a clear, winning response (Qxb4). That exchange lets Black capture on b4 and win a pawn, which outweighs White’s earlier d4‑center thrust. Thus the “lesson” of taking the centre with d4 is irrelevant; opening the c1 bishop to pin the knight and sacrifice development for a forced material gain is the real mistake.
- Errors: Reverses the meaning of the lesson note.

## 16. `e4 e5 Qh5 Nc6 Bc4 Nf6`

Verdict: blunder. Reply: Qxf7#. Material: 0. Result: model, 4.55 s.

- Template: Blunder. White can play Qxf7#, which is checkmate.
- LFM3: The engine labels Nf6 a blunder because Black’s own king‑side pawn advance (e5) creates a forced checkmate threat on f7 for White; the queen can capture on f7 and deliver checkmate immediately, so the move opens a winning line rather than a defensive one. Thus White’s best response Qxf7# ends the game with immediate checkmate, making Nf6 a self‑defeating move.
- Errors: Blames a pawn advance for a threat that the queen and bishop make.

## 17. `f3 e5 g4`

Verdict: blunder. Reply: Qh4#. Material: 0. Result: model, 2.61 s.

- Template: Blunder. Black can play Qh4#, which is checkmate.
- LFM3: The move g4 by White is a blunder because it gives Black an immediate checkmate threat with Qh4#; no legitimate defense can stop that forced mate. Therefore playing g4 is far worse than any alternative move.
- Errors: None serious.

## 18. `e4 e5 Bc4 Nc6 Qf3 d6`

Verdict: blunder. Reply: Qxf7#. Material: 0. Result: model, 2.85 s.

- Template: Blunder. White can play Qxf7#, which is checkmate.
- LFM3: Black’s move to d6 is called a blunder by the engine because it gives White an immediate checkmate with the queen on f7. White’s best response is Qxf7#, which delivers checkmate and wins the game instantly.
- Errors: None.

## 19. `e4 e5 Nf3 Nc6 Bc4 Nd4 Nxe5`

Verdict: ok. Reply: d5. Material: 0. Result: not asked, 0 s.

- Template: Playable, but not in this lesson.
- LFM3: the template was shown.

## 20. `e4 e5 Nf3 Nc6 Bc4 Bc5 Bxf7+`

Verdict: blunder. Reply: Kxf7. Material: 1. Result: fallback, 4.92 s.

- Template: Blunder. Black can play Kxf7 and win a pawn.
- LFM3: the template was shown.
