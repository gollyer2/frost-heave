import test from 'node:test';
import assert from 'node:assert/strict';
import type { Kind } from '../src/sim/ball.ts';
import { forecast } from '../src/sim/forecast.ts';
import { dash, meet } from '../src/sim/meet.ts';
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

test('a crystal passes you more than once: the circle always shows the next time', () => {
  const { m, b } = incoming({ value: 3, aim: 1.6 }); b.power = 'crystal'; const way = forecast(b, 3), a = m.a[0]; a.x = -3; a.z = 6;
  const first = way.findIndex((p) => p.z > 6) / 120, second = way.findIndex((p, k) => k > first * 120 + 5 && p.z < 6) / 120; assert.ok(first > 0.3 && second > first + 0.2, `${first} ${second}`);
  const q = meet(a, b, way, 0)!; assert.ok(Math.abs(q.eta - first) < 0.12, `it comes in ${first.toFixed(2)} s, the circle says ${q.eta.toFixed(2)}`);
  const late = Math.round((first + 0.1) * 120), r = meet(a, b, way, late)!; assert.ok(r, 'no circle for the way back'); assert.ok(Math.abs(r.eta - (second - late / 120)) < 0.2, `it is back in ${(second - late / 120).toFixed(2)} s, the circle says ${r.eta.toFixed(2)}`);
});

test('almost too late to run there: the dashed circle comes, and then a slide with open mitts gets the ball', () => {
  // Somebody stands in the middle, does nothing for a while, and then runs or slides.
  const after = (o: Parameters<typeof incoming>[0], wait: number, slide: boolean) => { const { m } = incoming(o); m.a[0].x = 0; const dir = Math.sign(o!.aim!); return !!find(play(m, 2.5, { hold: [[wait, 9]], at: (t) => (t >= wait ? { mx: dir, slide: slide && t < wait + 0.02 } : {}) }), 'catch'); };
  let said = 0, ran = 0; for (const value of [1, 3, 5, 7, 9]) for (const aim of [-4.2, -3.2, 3.2, 4.2]) for (let wait = 0; wait < 0.8; wait += 0.05) {
    const o = { value, aim, from: 0, z: 5.5 }, { m, b } = incoming(o), way = forecast(b); m.a[0].x = 0; play(m, wait); if (b.state !== 'fly') continue; const q = meet(m.a[0], b, way, Math.round(wait * 120)); if (!q) continue; const note = `value ${value} to ${aim} after ${wait.toFixed(2)} s`;
    if (dash(m.a[0], b, q)) { said++; assert.ok(after(o, wait, true), `${note}: a slide does not get it`); if (after(o, wait + 0.15, false)) ran++; } else if (after(o, wait, true) && !after(o, wait, false)) assert.ok(q.eta < 0.2, `${note}: only a slide gets it, and nobody says so`); // in the last moment it is too late to press anything
  }
  assert.ok(said > 25, `said ${said} times`); assert.ok(ran < said * 0.2, `whoever runs a moment later still gets ${ran} of ${said}`);
});

test('no dashed circle for a ball that is too high for a slide, or while you stand well', () => {
  const lob = incoming({ value: 3, kind: 'lob', aim: 4 }), l = meet(lob.m.a[0], lob.b, forecast(lob.b), 0); assert.ok(!l || l.y <= 1.2 || !dash(lob.m.a[0], lob.b, l));
  const near = incoming({ value: 3, aim: 0.8 }), way = forecast(near.b); play(near.m, 0.8, {}, {}, (t) => { const q = near.b.state === 'fly' && meet(near.m.a[0], near.b, way, Math.round(t * 120)); assert.ok(!q || !dash(near.m.a[0], near.b, q)); });
});
