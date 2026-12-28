// Checks the PGN files in openings/. GitHub runs this on every pull request.
//
// Run:  node check.js
// It reads the files with pgn.py and plays the moves with web/chess.js, as the app does.
// Errors make the check fail. Warnings do not.
'use strict';
const {execFileSync} = require('child_process');
const {Chess} = require('./web/chess.js');

const python = process.platform === 'win32' ? 'py' : 'python3';
const {openings, problems, conflicts} = JSON.parse(execFileSync(python,
  ['-c', 'import json, pgn; print(json.dumps(pgn.load("openings")))'],
  {cwd: __dirname, encoding: 'utf8', maxBuffer: 64 * 1024 * 1024}));

let errors = 0, warnings = 0;
// On GitHub, "::error" and "::warning" also show the message on the pull request.
const escape = s => s.replace(/%/g, '%25').replace(/\r/g, '%0D').replace(/\n/g, '%0A');
function report(level, message) {
  level === 'error' ? errors++ : warnings++;
  console.log(process.env.GITHUB_ACTIONS ? `::${level}::${escape(message)}` : `${level}: ${message}`);
}

// A custom start position is skipped on purpose. Anything else means lines are lost.
for (const p of problems) report(p.includes('does not start from the first position') ? 'warning' : 'error', p);

// pgn.py joins these, so the comparison of comments below cannot see them.
for (const c of conflicts) report('warning', c);

const numbered = moves => moves.map((m, i) => i % 2 ? m : `${i / 2 + 1}. ${m}`).join(' ');

const positionKey = (side, chess) => side + ' ' + chess.fen().split(' ').slice(0, 4).join(' ');

// Your side and position -> the moves the files tell you to play there.
const answers = new Map();
for (const {key: file, side, lines} of openings) {
  for (const {name, moves} of lines) {
    const chess = new Chess(), played = [];
    let asks = 0;
    for (const word of moves) {
      const yours = chess.turn() === side;
      const position = positionKey(side, chess);
      let san;
      try { san = chess.move(word).san; }
      catch {
        report('error', `${file}: ${name}: "${word}" is not a legal move after ${numbered(played) || 'the start'}`);
        break;
      }
      if (yours) {
        asks++;
        if (!answers.has(position)) answers.set(position, {after: numbered(played), moves: new Map()});
        const found = answers.get(position).moves;
        if (!found.has(san)) found.set(san, new Map());
        if (!found.get(san).has(file)) found.get(san).set(file, name);
      }
      played.push(san);
    }
    // The app skips a line like this. (White's first move is shown, not asked.)
    if (played.length === moves.length && asks <= (side === 'w' ? 1 : 0)) {
      report('error', `${file}: ${name}: it has no move for you to play`);
    }
  }
}

// A comment belongs to a side, a position and a move, so one move is explained once.
const explained = new Map();
// Plays the moves and collects their comments. Stops at a move that is not legal.
function follow(chess, side, moves, comments, played, where) {
  for (const [i, word] of moves.entries()) {
    const position = positionKey(side, chess);
    let san;
    try { san = chess.move(word).san; }
    catch { return word; }
    if (comments[i]) {
      const key = position + ' ' + san;
      const first = explained.get(key);
      if (!first) explained.set(key, {text: comments[i], where});
      else if (first.text !== comments[i] && !first.reported) {
        first.reported = true;
        report('warning', `Two different comments for ${san} after ${numbered(played) || 'the start'}: ` +
          `${first.where} and ${where}`);
      }
    }
    played.push(san);
  }
}

for (const {key: file, side, lines, warnings: marked} of openings) {
  // An illegal move in a line was reported above.
  for (const {name, moves, comments} of lines) follow(new Chess(), side, moves, comments, [], `${file}: ${name}`);
  for (const {after, moves, mark, comments} of marked) {
    const chess = new Chess(), played = [];
    const where = `${file}: warning ${moves[0]}${mark}`;
    if (follow(chess, side, after, [], played, where)) continue; // also in a line
    const position = positionKey(side, chess);
    const wrong = follow(chess, side, moves, comments, played, where);
    if (wrong) report('error', `${where}: "${wrong}" is not a legal move after ${numbered(played) || 'the start'}`);
    const san = played[after.length];
    if (answers.get(position)?.moves.has(san)) {
      report('warning', `${where} after ${numbered(after) || 'the start'} is also a lesson move`);
    }
  }
}

// Two moves in one file are a choice its author made. Across two files it is likely a mistake.
for (const {after, moves} of answers.values()) {
  const files = new Set([...moves.values()].flatMap(f => [...f.keys()]));
  if (moves.size < 2 || files.size < 2) continue;
  const choices = [...moves].map(([san, f]) =>
    `${san} (${[...f].map(([file, name]) => `${file}: ${name}`).join('; ')})`);
  report('warning', `Different moves ${after ? 'after ' + after : 'at the start'}: ${choices.join(' or ')}`);
}

console.log(`Checked ${openings.length} files: ${errors} errors, ${warnings} warnings.`);
process.exitCode = errors ? 1 : 0;
