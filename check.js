// Checks the PGN files in openings/. GitHub runs this on every pull request.
//
// Run:  node check.js
// It reads the files with pgn.py and plays the moves with web/chess.js, as the app does.
// Errors make the check fail. Warnings do not.
'use strict';
const {execFileSync} = require('child_process');
const {Chess} = require('./web/chess.js');

const python = process.platform === 'win32' ? 'py' : 'python3';
const {openings, problems} = JSON.parse(execFileSync(python,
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

const numbered = moves => moves.map((m, i) => i % 2 ? m : `${i / 2 + 1}. ${m}`).join(' ');

// Your side and position -> the moves the files tell you to play there.
const answers = new Map();
for (const {key: file, side, lines} of openings) {
  for (const {name, moves} of lines) {
    const chess = new Chess(), played = [];
    let asks = 0;
    for (const word of moves) {
      const yours = chess.turn() === side;
      const position = side + ' ' + chess.fen().split(' ').slice(0, 4).join(' ');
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
