import test from 'node:test';
import assert from 'node:assert/strict';
import { COURT, DT, FALL, REST } from '../src/sim/tune.ts';
import { find, incoming, play } from './help.ts';

const deep = (z: number) => Math.abs(z) - COURT.half;

test('whoever is hit flies into the bank behind them, lies there and climbs out before the next serve', () => {
  for (const to of [0, 1] as const) for (const [value, z] of [[1, 2], [4, 6], [9, 9]]) {
    const { m } = incoming({ to, value, z }), a = m.a[to];
    let hit = -1, inBank = -1, out = -1, far = 0, px = a.x, py = a.y, pz = a.z, high = 0;
    const log = play(m, 5, {}, {}, (t) => {
      far = Math.max(far, Math.hypot(a.x - px, a.y - py, a.z - pz)); px = a.x; py = a.y; pz = a.z;
      if (hit < 0) { if (a.hands === 'down') hit = t; return; }
      high = Math.max(high, a.y);
      if (inBank < 0 && deep(a.z) > 0) inBank = t;
      if (inBank > 0 && out < 0 && deep(a.z) < -0.35) out = t;
    });
    const p = find(log, 'point')!, s = find(log, 'serve')!;
    assert.equal(p.why, 'hit');
    assert.ok(inBank - hit < 0.75, `${z} m from the line: in the bank after ${(inBank - hit).toFixed(2)} s`);
    assert.ok(out - inBank > 0.6, `lies only ${(out - inBank).toFixed(2)} s`);
    assert.ok(out < s.at, 'still in the bank when the next serve begins');
    assert.ok(Math.abs(s.at - p.at - REST.hit) < 0.05);
    assert.equal(a.hands, 'free'); assert.equal(a.y, 0); assert.ok(deep(a.z) < -0.35);
    assert.ok(far / DT < 26, `jumps by ${far.toFixed(2)} m in one step`);
    assert.ok(high > 0.15, 'slides along the ground instead of flying');
  }
});

test('whoever is pushed into the bank sinks in where they stand', () => {
  const { m, arrives } = incoming({ value: 9, z: 9.3 }), a = m.a[0];
  let x = 9;
  const log = play(m, 4.5, { hold: [[arrives - 0.08, arrives + 1]] }, {}, () => { if (a.hands === 'down' && x === 9) x = a.x; });
  assert.equal(find(log, 'point')!.why, 'buried');
  assert.ok(Math.abs(a.x - x) < 0.3);
  assert.equal(a.hands, 'free');
});

test('the one who falls stays inside the walls, and tells when they hit the snow', () => {
  const { m } = incoming({ value: 5, aim: -4.2 }), a = m.a[0];
  a.x = -4.2;
  let most = 0;
  const log = play(m, 4, {}, {}, () => { most = Math.max(most, Math.abs(a.x)); });
  assert.ok(most <= COURT.wide - 0.3);
  const e = find(log, 'fall')!;
  assert.equal(e.side, 0); assert.ok(Math.abs(e.x + 4.2) < 0.5); assert.ok(e.at - find(log, 'point')!.at < 0.75);
  assert.ok(find(log, 'climb')!.at - e.at > 0.3 && FALL.climb < REST.hit);
});

test('after the last point the loser gets up again too', () => {
  const { m } = incoming({ value: 9 });
  m.score = [3, 8];
  play(m, 6);
  assert.equal(m.phase, 'over'); assert.equal(m.a[0].hands, 'free'); assert.ok(deep(m.a[0].z) < -0.35);
});
