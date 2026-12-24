import test from 'node:test';
import assert from 'node:assert/strict';
import { launch, type Kind } from '../src/sim/ball.ts';
import { forecast } from '../src/sim/forecast.ts';
import { noInput } from '../src/sim/athlete.ts';
import { dash, hangs, meet } from '../src/sim/meet.ts';
import { COURT, DT, radius } from '../src/sim/tune.ts';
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

test('ice that comes back from behind has no circle: nobody can catch it there', () => {
  const { m, b } = incoming({ value: 3, aim: 2.6 }); b.power = 'crystal'; const way = forecast(b), a = m.a[0]; a.x = -3; assert.ok(meet(a, b, way, 0), 'no circle on its way there');
  let back = 0; play(m, 2, {}, {}, () => { if (b.banks && b.state === 'fly') { back++; assert.equal(meet(a, b, forecast(b), 0), null); } }); assert.ok(back > 20, `${back}`);
});

test('the circle is as wide as your mitts will reach, also round a ball that grows on its way', () => {
  const { m, b } = incoming({ value: 2, aim: 1 }); b.power = 'avalanche'; const q = meet(m.a[0], b, forecast(b), 0)!; assert.ok(Math.abs(q.r - radius(5)) < 1e-9, `${q.r}`);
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

// ---- a Time Snowball that hangs

/** A Time Snowball on its way to you, and somebody who stands `off` metres beside the place where it will hang. */
const hanging = (kind: Kind, value: number, off = 0) => {
  const { m, b } = incoming({ kind, value, z: 6, y: kind === 'lob' ? 2 : kind === 'skim' ? 0.3 : 1.05 }); b.power = 'time'; launch(b, kind, 0, 6, b.speed); const h = hangs(b); m.a[0].x = b.x + off; m.a[0].z = COURT.line; let got = false;
  for (let t = 0; t < 3 && !got; t += DT) { const w = m.balls[0]?.wait ?? 0; m.step({ ...noInput(0), down: w > 0, press: w > 0 && w < 0.4 && w + DT >= 0.4 }, noInput(1)); got = w > 1.5 * DT && m.events.some((e) => e.t === 'catch' && e.side === 0); // while it hangs, not when it comes past
    if (m.events.some((e) => e.t === 'go')) break; }
  return { h, got };
};
test('the front circle shows how near you have to stand to a hanging ball', () => {
  for (const [kind, value] of [['drive', 1], ['drive', 7], ['lob', 4], ['skim', 2], ['skim', 8]] as const) {
    const { h } = hanging(kind, value); assert.ok(h, kind); const reach = Math.sqrt(h.reach ** 2 - (COURT.line - h.z) ** 2);
    assert.ok(hanging(kind, value, reach - 0.06).got, `${kind} ${value}: standing inside of it is near enough`); assert.ok(!hanging(kind, value, reach + 0.06).got, `${kind} ${value}: standing outside is too far`);
  }
});
test('there is no front circle under a ball that hangs above everybody', () => {
  const { b } = incoming({}); b.power = 'time'; b.wait = 0.5; assert.ok(hangs(b)); b.y = 3; assert.equal(hangs(b), null);
});
test('and none for a ball that does not hang, or has already flown on', () => {
  const { b } = incoming({}); assert.equal(hangs(b), null); b.power = 'time'; assert.ok(hangs(b)); b.rush = 1.6; assert.equal(hangs(b), null);
});
