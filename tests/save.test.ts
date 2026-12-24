import test from 'node:test';
import assert from 'node:assert/strict';
import { load } from '../src/game/save.ts';

/** What the game finds when it starts on a computer where this was stored. */
function found(stored: unknown) { (globalThis as Record<string, unknown>).localStorage = { getItem: () => (stored === undefined ? null : JSON.stringify(stored)) }; return load(); }
const old = { learned: ['first'], won: { bruno: { score: [15, 2], rally: 5 } }, set: { sound: 0.5, music: 0.6, sense: 1.2, quality: 'auto', pace: 1, shake: 1 } };

test('wins from before there were hard and easy rivals count as easy ones, so that a hard win replaces them', () => {
  const s = found(old); assert.deepEqual(s.won.bruno, { score: [15, 2], rally: 5, easy: true }); assert.equal(s.set.easy, 0); assert.equal(s.set.sense, 1.2);
});
test('wins since then stay what they are', () => {
  const s = found({ ...old, set: { ...old.set, easy: 0 } }); assert.deepEqual(s.won.bruno, { score: [15, 2], rally: 5 });
});
test('a new computer, or one with rubbish in its memory, starts the game from the beginning', () => {
  assert.deepEqual(found(undefined).won, {}); (globalThis as Record<string, unknown>).localStorage = { getItem: () => '{' }; assert.deepEqual(load().learned, []);
});
