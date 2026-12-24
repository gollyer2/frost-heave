import { strict as assert } from 'node:assert';
import { test } from 'node:test';
import type { Kind } from '../src/sim/ball.ts';
import { count, find, incoming, play } from './help.ts';

// Behind her own house nobody has ever knocked Oda over: whatever would hit her, she has in her mitts.
for (const kind of ['drive', 'curve', 'skim', 'smash'] as Kind[]) test(`a ${kind} right at her ends in her mitts, not in the bank`, () => {
  const { m } = incoming({ to: 1, kind, value: 5 }); m.sure[1] = true; const log = play(m, 1.6);
  assert.equal(count(log, 'point'), 0, log.map((e) => e.t).join(', ')); assert.equal(find(log, 'catch')?.side, 1);
});

test('even while her hands are still locked from a miss', () => {
  const { m, arrives } = incoming({ to: 1, value: 5 }); m.sure[1] = true;
  const log = play(m, 1.6, {}, { hold: [[arrives - 0.2, arrives - 0.15]] });
  assert.equal(count(log, 'miss'), 1); assert.equal(find(log, 'catch')?.side, 1);
});

test('the heaviest ball does not push her into the bank', () => {
  const { m, arrives } = incoming({ to: 1, value: 8, z: 9.2 }); m.sure[1] = true;
  const log = play(m, 1.6, {}, { hold: [[arrives + 0.06, 9]] });
  assert.equal(find(log, 'catch')?.perfect, false); assert.equal(count(log, 'point'), 0);
});

test('everybody else is still hit', () => { const { m } = incoming({ to: 1, value: 5 }); assert.equal(find(play(m, 1.6), 'point')?.why, 'hit'); });
