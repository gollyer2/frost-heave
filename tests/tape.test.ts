import test from 'node:test';
import assert from 'node:assert/strict';
import { Rival } from '../src/ai/rival.ts';
import { STYLES } from '../src/ai/styles.ts';
import type { Input } from '../src/sim/athlete.ts';
import { Match, type MatchEvent } from '../src/sim/match.ts';
import { Tape } from '../src/sim/tape.ts';

const state = (m: Match) => JSON.stringify([m.a, m.balls, m.score, m.phase, m.t]);
type End = Extract<MatchEvent, { t: 'point' }>;
/** A whole match of two computer players with a tape running, up to a second after its last point. */
function match(seed: number, power = false) {
  const m = new Match({ target: 9 }), p = new Rival(0, STYLES.oda, seed), q = new Rival(1, STYLES.magnus, seed + 50), tape = new Tape(); let end: End | null = null, after = 0;
  if (power) m.powers = [['crystal'], ['time']];
  while (after < 120 && m.t < 600) {
    const i0 = p.input(m), i1 = q.input(m); m.step(i0, i1); tape.take(m, i0, i1);
    for (const e of m.events) if (e.t === 'point') end = e; if (m.phase === 'over') after++;
  }
  return { m, tape, end: end! };
}

test('a copy of a match goes on exactly like the match itself, and leaves it alone', () => {
  const m = new Match(), p = new Rival(0, STYLES.oda, 3), q = new Rival(1, STYLES.pim, 4), step = () => { const i: [Input, Input] = [{ ...p.input(m) }, { ...q.input(m) }]; m.step(...i); return i; };
  for (let k = 0; k < 900; k++) step();
  const c = m.copy(), was = state(m); assert.equal(state(c), was);
  const pressed: [Input, Input][] = [], went: string[] = []; for (let k = 0; k < 1500; k++) { pressed.push(step()); went.push(state(m)); }
  assert.equal(state(c), was); pressed.forEach((i, k) => { c.step(...i); if (k % 100 === 99) assert.equal(state(c), went[k]); });
});

test('the tape shows the last exchange again, down to the same point', () => {
  let seen = 0;
  for (let seed = 1; seed <= 24; seed++) {
    const { m, tape, end } = match(seed, seed % 2 === 0); if (m.phase !== 'over' || end.why === 'crumbled') continue; seen++;
    const r = tape.last()!, c = r.from.copy(); assert.ok(r, `a tape for ${end.why}`); let again: End | null = null, thrown = -1;
    r.presses.forEach((i, k) => { c.step(...i); for (const e of c.events) { if (e.t === 'point' && !again) { again = e; assert.equal(k + 1, r.struck); } if (e.t === 'throw' && thrown < 0) thrown = k + 1; } });
    assert.deepEqual(again, end); assert.equal(thrown, r.thrown); assert.ok(r.thrown > 0 && r.thrown < r.struck, `thrown at ${r.thrown}, struck at ${r.struck}`); assert.equal(state(c), state(m));
  }
  assert.ok(seen > 12);
});
