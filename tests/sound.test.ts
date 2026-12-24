import test from 'node:test';
import assert from 'node:assert/strict';
import { noInput } from '../src/sim/athlete.ts';
import { Match } from '../src/sim/match.ts';
import { DT } from '../src/sim/tune.ts';
import { MatchSound } from '../src/sound/game.ts';
import type { Mixer } from '../src/sound/mixer.ts';

const LEAD = 0.28, LAG = 0.03;
/** Swings a ball for two turns, at this speed of the game. When it came past the front, and when a whoosh was loudest, in seconds of the player. */
function swing(pace: number, value: number) {
  let now = 0; const heard: number[] = [], passed: number[] = [];
  const paper = { ear: { x: 0, z: 0 }, lag: LAG, lead: () => LEAD, loop() {}, score() {}, play(name: string, o: { delay?: number } = {}) { if (name.startsWith('whoosh')) heard.push(now + (o.delay ?? 0) + LEAD + LAG); } };
  const s = new MatchSound(paper as unknown as Mixer), m = new Match(), hold = { ...noInput(0), down: true }; m.give(0, value); let owed = 0;
  while (passed.length < 2 && now < 6) { now += 1 / 240; owed += pace / 240; while (owed >= DT) { owed -= DT; m.step(hold, noInput(1)); if (m.events.some((e) => e.t === 'pass')) passed.push(now); } s.frame(m, 1 / 240, { x: 0, z: 0 }, false, pace); }
  return { heard, passed };
}

for (const pace of [1, 0.85, 0.7]) test(`at ${pace * 100} % speed a whoosh is loudest when the ball comes past the front`, () => {
  for (const value of [2, 5, 9]) { const { heard, passed } = swing(pace, value); assert.equal(passed.length, 2); for (const p of passed) { const off = Math.min(...heard.map((h) => Math.abs(h - p))); assert.ok(off < 0.02, `ball ${value}: ${off.toFixed(3)} s off`); } }
});
