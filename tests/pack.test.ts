import { strict as assert } from 'node:assert';
import { test } from 'node:test';
import { noInput } from '../src/sim/athlete.ts';
import { Match } from '../src/sim/match.ts';
import { DT, PACK } from '../src/sim/tune.ts';

/** Holds the button for this many seconds and tells how heavy the packed ball got. */
const packed = (m: Match, seconds: number) => { for (let t = 0; t < seconds; t += DT) m.step({ ...noInput(0), press: t === 0, down: true }, noInput(1)); return m.held(0)!.value; };

test('a served ball never gets more than three layers in a match', () => assert.equal(packed(new Match(), 6), PACK.most));

test('for the last ball at home it may grow to nine', () => { const m = new Match(); m.pack = 9; assert.equal(packed(m, 0.4), 1); assert.equal(packed(m, 6), 9); });

test('somebody who only stands there is hit by it and lands in the bank', () => {
  const m = new Match({ target: 1e9 }); m.pack = 9; packed(m, 5); const seen: string[] = [];
  for (let t = 0; t < 4 && !seen.includes('fall'); t += DT) { m.step({ ...noInput(0), az: -6 }, noInput(1)); for (const e of m.events) seen.push(e.t === 'point' ? `${e.t} ${e.why} ${e.points}` : e.t); }
  assert.ok(seen.includes('point hit 9'), seen.join(', ')); assert.ok(seen.includes('fall'));
});
