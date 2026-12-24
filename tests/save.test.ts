import test from 'node:test';
import assert from 'node:assert/strict';
import { load, store } from '../src/game/save.ts';

/** A browser that remembers these things. */
function browser(kept: Record<string, string>) { (globalThis as Record<string, unknown>).localStorage = { getItem: (k: string) => kept[k] ?? null, setItem: (k: string, v: string) => { kept[k] = v; } }; return kept; }
const old = JSON.stringify({ learned: ['first-2', 'sanna-2'], won: { bruno: { score: [15, 2], rally: 5 } }, lost: { pim: 1 }, power: 'time', heaviest: 9, row: 12, set: { sound: 0.5, music: 0.1, sense: 1.4, quality: 'low', pace: 0.7, shake: 0, easy: 1 } });

test('whoever played against the old, easy rivals starts from the beginning, at full speed and against hard ones', () => {
  browser({ 'frost-heave-1': old }); const s = load();
  assert.deepEqual([s.learned, s.won, s.lost, s.power, s.heaviest, s.row], [[], {}, {}, null, 0, 0]); assert.equal(s.set.pace, 1); assert.equal(s.set.easy, 0);
});
test('mouse, sound and picture stay as they were set', () => {
  browser({ 'frost-heave-1': old }); const { sound, music, sense, quality, shake } = load().set;
  assert.deepEqual({ sound, music, sense, quality, shake }, { sound: 0.5, music: 0.1, sense: 1.4, quality: 'low', shake: 0 });
});
test('from then on progress is kept, and the old save is left alone', () => {
  const kept = browser({ 'frost-heave-1': old }), s = load(); s.learned.push('first-2'); s.won.bruno = { score: [15, 13], rally: 8 }; s.set.pace = 0.85; store(s);
  assert.deepEqual(load(), s); assert.equal(kept['frost-heave-1'], old);
});
test('a new computer, or one with rubbish in its memory, starts the game from the beginning', () => {
  browser({}); assert.deepEqual(load().won, {}); browser({ 'frost-heave-1': '{', 'frost-heave-2': '{' }); assert.deepEqual(load().learned, []);
});
