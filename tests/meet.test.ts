import test from 'node:test';
import assert from 'node:assert/strict';
import type { Kind } from '../src/sim/ball.ts';
import { forecast } from '../src/sim/forecast.ts';
import { meet } from '../src/sim/meet.ts';
import { COURT, radius } from '../src/sim/tune.ts';
import { find, incoming, play } from './help.ts';

// The circle on the snow must tell the truth: stand anywhere in it with open mitts, and the ball is yours when the ring closes.
for (const kind of ['drive', 'curve', 'lob', 'skim', 'smash'] as Kind[]) test(`whoever stands in the circle catches a ${kind}, at the moment it says`, () => {
  let seen = 0;
  for (const value of [1, 5, 9]) for (const aim of [-3, 0, 2.5]) for (const z of [3, 6, 8]) for (const part of [-0.9, 0, 0.9]) {
    const o = { value, kind, aim, from: 0.5, run: 3, y: kind === 'skim' ? 0.5 : kind === 'smash' ? 2.2 : 1.05, z }, { m, b } = incoming(o), a = m.a[0]; a.x = 0; a.z = z;
    const q = meet(a, b, forecast(b), 0); if (!q) continue;
    // Not always right there in one step, but it must hold once you are.
    const x = q.x + part * (q.reach + radius(value)); if (Math.abs(x) > COURT.wide - 0.35) continue;
    a.x = x; a.z = q.z; const log = play(m, 3, { hold: [[0, 9]] }), c = find(log, 'catch'); seen++;
    assert.ok(c, `value ${value}, aimed at ${aim}, you at ${z}: not caught ${part} of the way out (circle at ${q.x.toFixed(2)}, ${q.z.toFixed(2)})`);
    assert.ok(Math.abs(c.at - q.eta) < 0.07, `${kind} ${value}: it says ${q.eta.toFixed(3)}, it came at ${c.at.toFixed(3)}`);
  }
  assert.ok(seen > 30, `only ${seen} cases`);
});

test('a ball that has gone by needs no circle any more', () => {
  const { m, b } = incoming({ value: 2, aim: 3, from: 3 }), way = forecast(b); m.a[0].x = -3; let shown = 0, late = 0;
  play(m, 1.6, {}, {}, (t) => { if (b.state !== 'fly') return; const q = meet(m.a[0], b, way, Math.round(t * 120)); if (q) shown++; if (q && b.z > m.a[0].z + 1) late++; });
  assert.ok(shown > 30); assert.equal(late, 0);
});

test('a lob over your head keeps its circle where it comes down', () => {
  const { m, b } = incoming({ value: 2, kind: 'lob', aim: 0 }), way = forecast(b); m.a[0].z = 3; const q = meet(m.a[0], b, way, 0)!; assert.ok(q.z > 4 && q.z < 6, `${q.z}`);
  let last = 0; play(m, 1.2, {}, {}, (t) => { if (b.state === 'fly' && b.y > 2.4 && b.vy < 0) { const p = meet(m.a[0], b, way, Math.round(t * 120)); assert.ok(p); last = p.z; } }); assert.ok(Math.abs(last - q.z) < 0.1);
});
