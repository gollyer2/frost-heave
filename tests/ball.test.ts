import test from 'node:test';
import assert from 'node:assert/strict';
import { fly, launch, newBall, type Ball, type BallEvent, type Kind } from '../src/sim/ball.ts';
import { COURT, DT, THROW, radius, speedOf, turnTime } from '../src/sim/tune.ts';

const thrown = (kind: Kind, value: number, ax: number, az: number, o: { x?: number; y?: number; z?: number; speed?: number; run?: number } = {}): Ball => {
  const b = newBall(0, value);
  b.x = o.x ?? 0; b.y = o.y ?? 1; b.z = o.z ?? 5;
  launch(b, kind, ax, az, o.speed ?? speedOf(value), o.run ?? 0);
  return b;
};
const path = (b: Ball, out: BallEvent[] = [], most = 4) => {
  const p: { t: number; x: number; y: number; z: number }[] = [{ t: 0, x: b.x, y: b.y, z: b.z }];
  let banked = false;
  for (let t = DT; t < most && !banked; t += DT) { banked = fly(b, DT, out); p.push({ t, x: b.x, y: b.y, z: b.z }); }
  return { p, banked };
};
const at = (p: { x: number; y: number; z: number }[], z: number) => p.reduce((m, q) => (Math.abs(q.z - z) < Math.abs(m.z - z) ? q : m));

test('a ball grows, speeds up and takes longer to swing with its value, up to nine', () => {
  assert.equal(radius(1), 0.16); assert.ok(Math.abs(radius(9) - 0.55) < 1e-9); assert.equal(radius(12), radius(9));
  assert.equal(speedOf(1), THROW.speed); assert.ok(speedOf(9) > speedOf(1) * 1.35 && speedOf(9) < 21);
  assert.equal(turnTime(1), 0.5); assert.equal(turnTime(9), 0.75);
});

test('a drive goes straight through the aimed point at a height you can catch', () => {
  const { p } = path(thrown('drive', 3, 2, -6));
  const q = at(p, -6);
  assert.ok(Math.abs(q.x - 2) < 0.1, `x ${q.x}`);
  assert.ok(q.y > 0.7 && q.y < 1.5, `y ${q.y}`);
  for (const r of p) if (r.z < 5 && r.z > -6) assert.ok(Math.abs(r.x - (2 * (5 - r.z)) / 11) < 0.05, 'not straight');
});

test('a curve bends out to the side you run to and comes back to the aimed point', () => {
  for (const run of [3.9, -3.9]) {
    const { p } = path(thrown('curve', 3, 0, -6, { run }));
    const out = p.filter((q) => q.z > -6).reduce((m, q) => Math.max(m, q.x * Math.sign(run)), 0);
    assert.ok(out > 1.2, `only ${out} m out`);
    assert.ok(Math.abs(at(p, -6).x) < 0.2, `comes back to ${at(p, -6).x}`);
  }
});

test('a curve thrown beside the ice does not touch it', () => {
  const b = thrown('curve', 5, 3.6, -6, { x: 3.8, run: 3.9 });
  path(b);
  assert.equal(b.walls, 0);
});

test('a skimmer is just above the snow long before it reaches the line and stays there', () => {
  for (const v of [1, 5, 9]) {
    const { p } = path(thrown('skim', v, 1, -6, { y: 0.45 + radius(v) * 0.5 }));
    for (const q of p) if (q.z < 1 && q.z > -9) assert.ok(q.y - radius(v) < 0.12, `value ${v}: ${q.y - radius(v)} m of air at z ${q.z}`);
  }
});

test('a lob passes high above someone at the line and comes down where you point', () => {
  for (const v of [1, 4, 9]) {
    const { p } = path(thrown('lob', v, -2, -8, { y: 1.6 }));
    assert.ok(at(p, -2).y > 3, `height ${at(p, -2).y}`);
    const land = p.find((q) => q.y <= radius(v) + 0.03)!;
    assert.ok(Math.hypot(land.x + 2, land.z + 8) < 0.4, `lands at ${land.x}, ${land.z}`);
  }
});

test('a smash hits the snow where you point and kicks up higher than a metre', () => {
  const out: BallEvent[] = [];
  const { p } = path(thrown('smash', 4, 1, -5, { y: 2.2 }), out);
  const b = out.find((e) => e.t === 'bounce')!;
  assert.ok(Math.hypot(b.x - 1, b.z + 5) < 0.35, `bounces at ${b.x}, ${b.z}`);
  assert.ok(Math.max(...p.filter((q) => q.z < -5.3).map((q) => q.y)) > 1.1);
});

test('the ice sends the ball back into the court, however fast it is', () => {
  for (const speed of [14, 25, 40]) {
    const out: BallEvent[] = [];
    const b = thrown('drive', 9, 9, 0, { speed });
    const { p, banked } = path(b, out);
    assert.ok(out.some((e) => e.t === 'wall'));
    assert.ok(banked);
    for (const q of p) assert.ok(Math.abs(q.x) <= COURT.wide - radius(9) + 1e-6, `${q.x} is inside the ice`);
  }
});

test('whatever nobody catches ends in the bank', () => {
  for (const kind of ['drive', 'curve', 'skim', 'lob', 'smash'] as Kind[]) for (const v of [1, 9]) for (const ax of [-4.6, 0, 4.6]) for (const az of [-1, -6, -9.9]) {
    const { p, banked } = path(thrown(kind, v, ax, az, { run: 3, y: kind === 'smash' ? 2 : 1 }));
    assert.ok(banked, `${kind} ${v} to ${ax},${az} stops at z ${p.at(-1)!.z}`);
    for (const q of p) assert.ok(q.y >= radius(v) - 1e-6, 'below the snow');
  }
});
