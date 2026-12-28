// Tests the material shown for a mistake in Learn mode. Run with: node test_learn.js
'use strict';
const assert = require('assert');
const {execFileSync} = require('child_process');
global.Chess = require('./web/chess.js').Chess;
const {facts} = require('./web/learn.js');

// Plays the moves, then asks about `move` and the engine's reply line, both as SAN.
function run(opening, move, replies) {
  const game = new Chess();
  for (const san of opening.split(' ')) game.move(san);
  const made = game.move(move);
  const pv = replies.split(' ').map(san => game.move(san).lan);
  const {reply, material} = facts(made, pv);
  return [reply.san, material];
}

// Black wins a piece and White gets two pawns back after a check: one pawn net.
const fork = () => run('e4 e5 Nf3 Nc6 Bc4 Bc5', 'Bxf7+', 'Kxf7 Nxe5+ Nxe5 Qh5+ Kf8 Qxe5');
assert.deepStrictEqual(fork(), ['Kxf7', 1]);
// A simple capture.
assert.deepStrictEqual(run('e4 e5 Nf3 Nc6', 'Nxe5', 'Nxe5'), ['Nxe5', 2]);
assert.deepStrictEqual(run('e4 e5 Nf3 Nc6', 'Nxe5', 'Nxe5 d4 Nc6 d5'), ['Nxe5', 2]);
// An immediate mate.
assert.deepStrictEqual(run('f3 e5', 'g4', 'Qh4#'), ['Qh4#', 0]);
// The line stops in the middle of an exchange or on a check, so nothing is promised.
assert.deepStrictEqual(run('e4 e5 Nf3 Nc6 Bc4 Bc5', 'Bxf7+', 'Kxf7 Nxe5+'), ['Kxf7', 0]);
assert.deepStrictEqual(run('e4 e5 Nf3 Nc6 Bc4 Bc5', 'Bxf7+', 'Kxf7 Nxe5+ Nxe5 Qh5+'), ['Kxf7', 0]);
assert.deepStrictEqual(run('e4 e5 Nf3 Nc6 Bc4 Bc5', 'Bxf7+', 'Kxf7 Nxe5+ Nxe5 Qh5+ Kf8'), ['Kxf7', 0]);

// The template and the model both get the corrected number.
const [reply, material] = fork();
const python = process.platform === 'win32' ? 'py' : 'python3';
const body = JSON.stringify({verdict: 'blunder', side: 'w', move: 'Bxf7+', reply, material});
const [template, prompt] = JSON.parse(execFileSync(python, ['-c',
  'import json, sys, explain; f = explain.check(json.loads(sys.argv[1])); ' +
  'print(json.dumps([explain.template(f), explain.prompt(f)]))', body], {cwd: __dirname, encoding: 'utf8'}));
assert.strictEqual(template, 'Blunder. Black can play Kxf7 and win a pawn.');
assert.match(prompt, /Black wins a pawn\./);
console.log('Learn mode tests passed.');
