import test from 'node:test';
import assert from 'node:assert/strict';
import { CATCH, COURT, DT, pushOf, pushTime, turnTime } from '../src/sim/tune.ts';
import { count, find, incoming, play } from './help.ts';

test('the measured ball arrives', () => {
  const { arrives } = incoming();
  assert.ok(arrives > 0.4 && arrives < 1, `${arrives}`);
});

test('a press 0.1 s before the ball arrives catches it and adds one point of value', () => {
  const { m, b, arrives } = incoming({ value: 3 });
  const log = play(m, arrives + 0.1, { hold: [[arrives - 0.1, 9]] });
  const c = find(log, 'catch');
  assert.ok(c, 'not caught');
  assert.equal(c.value, 4); assert.equal(b.value, 4); assert.equal(b.state, 'held'); assert.equal(b.by, 0);
  assert.deepEqual(b.bands, [1, 1, 1, 0]);
  assert.equal(c.perfect, false);
});

test('value stops at nine', () => {
  const { m, b, arrives } = incoming({ value: 9 });
  play(m, arrives + 0.05, { hold: [[arrives, 9]] });
  assert.equal(b.state, 'held'); assert.equal(b.value, 9); assert.equal(b.bands.length, 9);
});

test('a press 0.17 s early claps on nothing, locks the hands and the ball hits', () => {
  const { m, arrives } = incoming();
  const log = play(m, arrives + 0.3, { hold: [[arrives - 0.17, arrives - 0.1]] });
  const miss = find(log, 'miss')!;
  assert.ok(Math.abs(miss.at - (arrives - 0.17 + CATCH.early)) < 0.02);
  assert.equal(find(log, 'catch'), undefined);
  assert.equal(find(log, 'point')?.why, 'hit');
});

test('a press 0.05 s late is still a catch, 0.1 s late is a hit', () => {
  const a = incoming();
  assert.ok(find(play(a.m, a.arrives + 0.3, { hold: [[a.arrives + 0.05, 9]] }), 'catch'));
  const b = incoming();
  const log = play(b.m, b.arrives + 0.3, { hold: [[b.arrives + 0.1, 9]] });
  assert.equal(find(log, 'catch'), undefined);
  assert.equal(find(log, 'point')?.why, 'hit');
});

test('within 0.035 s either way the catch is perfect', () => {
  for (const [off, perfect] of [[-0.08, false], [-0.055, false], [-0.025, true], [0, true], [0.025, true], [0.055, false]] as const) {
    const { m, arrives } = incoming();
    const c = find(play(m, arrives + 0.2, { hold: [[arrives + off, 9]] }), 'catch');
    assert.ok(c, `not caught at ${off}`);
    assert.equal(c.perfect, perfect, `at ${off} (measured ${c.off})`);
  }
});

test('an ordinary catch pushes you back by the weight of the ball, a perfect one does not', () => {
  for (const v of [2, 6]) {
    const a = incoming({ value: v, z: 5 });
    play(a.m, a.arrives + pushTime(v) + 0.1, { hold: [[a.arrives - 0.1, 9]] });
    assert.ok(Math.abs(a.m.a[0].z - 5 - pushOf(v)) < 0.06, `${a.m.a[0].z - 5} m for value ${v}`);
    const b = incoming({ value: v, z: 5 });
    play(b.m, b.arrives + pushTime(v) + 0.1, { hold: [[b.arrives, 9]] });
    assert.ok(Math.abs(b.m.a[0].z - 5) < 0.01);
  }
});

test('pushed into the bank you are buried and the rally is lost for the full value', () => {
  const { m, arrives } = incoming({ value: 6, z: COURT.half - 1 });
  const p = find(play(m, arrives + 0.6, { hold: [[arrives - 0.1, 9]] }), 'point')!;
  assert.equal(p.why, 'buried'); assert.equal(p.side, 1); assert.equal(p.points, 7);
});

test('a perfect catch saves you at the bank', () => {
  const { m, arrives } = incoming({ value: 6, z: COURT.half - 0.6 });
  const log = play(m, arrives + 0.4, { hold: [[arrives, 9]] });
  assert.ok(find(log, 'catch')); assert.equal(find(log, 'point'), undefined);
});

/** Tries a slide at several moments with a press at several moments. */
const slides = (o: Parameters<typeof incoming>[0], x: number, ok: (log: ReturnType<typeof play>) => boolean) => {
  const { arrives } = incoming(o), good: { slide: number; press: number; log: ReturnType<typeof play> }[] = [];
  for (let go = arrives - 0.2; go < arrives; go += DT) for (let press = arrives - 0.1; press < arrives + 0.15; press += 2 * DT) {
    const c = incoming(o); c.m.a[0].x = x;
    const log = play(c.m, arrives + 0.9, { at: (t) => ({ mx: t > go ? 1 : 0, slide: t > go }), hold: [[press, press + 0.05]] });
    if (ok(log)) good.push({ slide: go - arrives, press: press - arrives, log });
  }
  return good;
};
const spread = (v: number[]) => Math.max(...v) - Math.min(...v);

test('standing you cannot catch a skimmer, sliding into it you can', () => {
  const o = { kind: 'skim', y: 0.5 } as const, { arrives } = incoming(o);
  const flight = arrives > 0 ? arrives : 0.72;
  for (let p = flight - 0.15; p < flight + 0.15; p += DT * 2) {
    const log = play(incoming(o).m, 1.6, { hold: [[p, 9]] });
    assert.equal(find(log, 'catch'), undefined); assert.equal(find(log, 'point')?.why, 'hit');
  }
  let caught = 0;
  for (let go = flight - 0.35; go < flight; go += 0.02) for (let press = flight - 0.1; press < flight + 0.05; press += 0.02) {
    const c = incoming(o); c.m.a[0].x = -1.5;
    if (find(play(c.m, 1.4, { at: (t) => ({ mx: t > go ? 1 : 0, slide: t > go }), hold: [[press, 9]] }), 'catch')) caught++;
  }
  assert.ok(caught > 20, `${caught} ways`);
});

test('a jump clears a skimmer, which then ends in the bank for half the value', () => {
  let good = 0;
  for (let j = 0.1; j < 0.8; j += 0.02) {
    const p = find(play(incoming({ kind: 'skim', y: 0.5, value: 3 }).m, 2, { at: (t) => ({ jump: t > j }) }), 'point')!;
    if (p.why === 'past') { good++; assert.equal(p.points, 2); }
  }
  assert.ok(good * 0.02 > 0.25, `a jump works for ${good * 0.02} s`);
});

test('beyond arm\'s reach there is no catch and the ball goes past', () => {
  const { m, b } = incoming({ aim: CATCH.reach + 0.6 });
  void b;
  const log = play(m, 1.6, { hold: [[0.6, 9]] });
  assert.equal(find(log, 'catch'), undefined);
  assert.equal(find(log, 'point')?.why, 'past');
});

test('within arm\'s reach beside the body it can be caught', () => {
  const { m, arrives } = incoming({ aim: 1.1 });
  assert.ok(arrives > 0);
  assert.ok(find(play(m, arrives + 0.2, { hold: [[arrives, 9]] }), 'catch'));
});

test('slip catch: out of the way, caught behind the back, no push, back sooner than after any other catch', () => {
  for (const value of [2, 5, 8]) {
    const good = slides({ value, z: 6 }, 0, (log) => !!find(log, 'catch')?.slip);
    assert.ok(good.length, `value ${value}: no slip catch possible`);
    // A person has to be able to do it: room for error in the slide and in the press.
    assert.ok(spread(good.map((g) => g.slide)) > 0.07, `value ${value}: slide within ${spread(good.map((g) => g.slide))} s`);
    assert.ok(spread(good.map((g) => g.press)) > 0.04, `value ${value}: press within ${spread(good.map((g) => g.press))} s`);
    for (const g of good) {
      const c = find(g.log, 'catch')!, w = find(g.log, 'pass')!;
      assert.equal(c.perfect, true);
      assert.ok(w.at - c.at < turnTime(value + 1) * 0.62, `${w.at - c.at} s to the first pass`);
    }
  }
});

test('clicking wildly catches less than half of the balls', () => {
  let caught = 0;
  for (let k = 0; k < 40; k++) {
    const phase = k * 0.0165, hold = Array.from({ length: 40 }, (_, n) => [phase + n * 0.1, phase + n * 0.1 + 0.05] as [number, number]);
    caught += Math.min(1, count(play(incoming().m, 1.2, { hold }), 'catch'));
  }
  assert.ok(caught < 20, `${caught} of 40`);
});

test('who reaches for a ball and misses the moment is taken along by it, who keeps the hands down is not', () => {
  for (const aim of [0.85, -0.85]) {
    const a = incoming({ aim, value: 3 }), dodge = find(play(a.m, 1.6), 'point')!;
    assert.equal(dodge.why, 'past'); assert.equal(dodge.points, 2);
    const b = incoming({ aim, value: 3 }), miss = find(play(b.m, 1.6, { hold: [[b.arrives - 0.2, b.arrives - 0.1]] }), 'point')!;
    assert.equal(miss.why, 'hit'); assert.equal(miss.points, 3);
  }
});
