import test from 'node:test';
import assert from 'node:assert/strict';
import { better, load, store, type Won } from '../src/game/save.ts';

/** A browser that remembers these things. */
function browser(kept: Record<string, string>) { (globalThis as Record<string, unknown>).localStorage = { getItem: (k: string) => kept[k] ?? null, setItem: (k: string, v: string) => { kept[k] = v; } }; return kept; }
const old = JSON.stringify({ learned: ['first-2', 'sanna-2'], won: { bruno: { score: [15, 2], rally: 5 } }, lost: { pim: 1 }, power: 'time', heaviest: 9, row: 12, set: { sound: 0.5, music: 0.1, sense: 1.4, quality: 'low', pace: 0.7, shake: 0, easy: 1 } });

test('whoever played against the old, easier rivals starts the cup from the beginning: full speed, normal rivals, nothing won', () => {
  for (const key of ['frost-heave-1', 'frost-heave-2']) { browser({ [key]: old }); const s = load(); assert.deepEqual([s.won, s.lost, s.power, s.heaviest, s.row], [{}, {}, null, 0, 0], key); assert.equal(s.set.pace, 1); assert.equal(s.set.level, 1); assert.ok(!('easy' in s.set)); }
});
test('whoever played an older version begins with the lesson again, whatever they had learned and won', () => {
  for (const key of ['frost-heave-1', 'frost-heave-2', 'frost-heave-3']) { browser({ [key]: old }); const s = load(); assert.deepEqual([s.learned, s.won, s.power], [[], {}, null], key); }
});
test('the level chosen in the last version stays, for it means the same', () => {
  browser({ 'frost-heave-3': JSON.stringify({ learned: ['first-2'], won: { bruno: { score: [15, 9], rally: 5, level: 2 } }, set: { sound: 0.3, pace: 0.85, level: 2 } }) }); const s = load(); assert.deepEqual([s.set.level, s.set.sound, s.won, s.learned], [2, 0.3, {}, []]);
});
test('mouse, sound and picture stay as they were set', () => {
  for (const key of ['frost-heave-1', 'frost-heave-2']) { browser({ [key]: old }); const { sound, music, sense, quality, shake } = load().set; assert.deepEqual({ sound, music, sense, quality, shake }, { sound: 0.5, music: 0.1, sense: 1.4, quality: 'low', shake: 0 }); }
});
test('from then on progress is kept, and the old saves are left alone', () => {
  const kept = browser({ 'frost-heave-1': old, 'frost-heave-2': old }), s = load(); s.won.bruno = { score: [15, 13], rally: 8, level: 3 }; s.set.pace = 0.85; s.set.level = 3; s.power = 'echo'; store(s);
  assert.deepEqual(load(), s); assert.equal(kept['frost-heave-1'], old); assert.equal(kept['frost-heave-2'], old);
});
test('a new computer, or one with rubbish in its memory, starts the game from the beginning', () => {
  browser({}); assert.deepEqual(load().won, {}); browser({ 'frost-heave-1': '{', 'frost-heave-2': '{', 'frost-heave-3': '{', 'frost-heave-4': '{' }); assert.deepEqual(load().learned, []); browser({ 'frost-heave-2': '{"learned":3}' }); assert.deepEqual(load().learned, []);
});
test('a win against stronger rivals counts for more than any other, then the one with fewer points against you', () => {
  const w = (level: Won['level'], lost: number): Won => ({ score: [15, lost], rally: 5, level });
  assert.ok(better(undefined, w(0, 14))); assert.ok(better(w(1, 0), w(2, 14)) && !better(w(2, 14), w(1, 0))); assert.ok(better(w(2, 13), w(2, 9)) && !better(w(2, 9), w(2, 13)) && !better(w(2, 9), w(2, 9)));
});
